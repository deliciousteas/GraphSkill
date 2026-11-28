import json
import math
from pathlib import Path
from datetime import datetime
import random
import re
import time
from typing import Dict, Any, List, Optional
import sys
from tqdm import tqdm


# Add project root to path for imports
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Load environment variables
try:
    import load_env
    print("✓ API keys loaded from .env file")
except ImportError:
    print("⚠ Warning: load_env not found, ensure API keys are set manually")

from utils.get_llm_response_generator import create_code_generator
from utils.shared.json_utils import save_dict_to_json
from utils.complexgraph_utils import *
from utils.code_execution_utils import (
    extract_code_from_response,
    execute_code_with_timeout,
    compare_results_type_aware
)
from utils.complexgraph_codingagent_utils import (
    create_code_generation_prompt,
    create_error_correction_prompt,
    load_test_case_from_file
)
from utils.dataset_config import get_dataset_config

# Retrieval agent utilities
try:
    from utils.retrieval_agent import retrieve_doc
    HAS_RETAGENT = True
except ImportError:
    HAS_RETAGENT = False
    print("⚠ Warning: Retrieval agent not available")


def _slugify(value: str) -> str:
    """Convert a configuration value into a filesystem-friendly name."""
    return re.sub(r"[^A-Za-z0-9._+-]+", "-", value).strip("-") or "none"


def evaluate_retrieval_quality(retrieved_docs, task_name: str, groundtruth: Dict[str, List[str]]):
    """Score retrieved documentation against the project's task ground truth."""
    required_docs = groundtruth.get(task_name)
    if not required_docs:
        return None

    if retrieved_docs is None:
        retrieved_docs = []
    elif isinstance(retrieved_docs, str):
        retrieved_docs = [retrieved_docs]

    retrieved_docs = [str(doc) for doc in retrieved_docs]
    retrieved_set = set(retrieved_docs)
    required_set = set(required_docs)
    hits = len(required_set & retrieved_set)
    recall = hits / len(required_set) if required_set else 1.0
    precision = hits / len(retrieved_docs) if retrieved_docs else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "required": len(required_set),
        "predicted": len(retrieved_set),
        "hit": hits,
        "all_hit": hits == len(required_set),
        "recall": recall,
        "precision": precision,
        "f1": f1,
    }


def evaluate_experiment_results(
    all_results: List[Dict[str, Any]],
    model_name: str,
    dataset: str,
    top_k: int,
    task_instance_percentage: float = 100.0,
    sampling_seed: int = 42,
):
    """Use the shared evaluator and add metadata for this sensitivity run."""
    evaluation_results = evaluate_all_results(all_results)

    task_count = len(all_results)
    retrieval_times = [float(result.get("retrieval_time", 0.0) or 0.0) for result in all_results]
    generation_times = [float(result.get("code_generation_time", 0.0) or 0.0) for result in all_results]
    total_times = [float(result.get("total_time", 0.0) or 0.0) for result in all_results]
    estimated_input_tokens = sum(int(result.get("estimated_input_tokens", 0) or 0) for result in all_results)
    estimated_output_tokens = sum(int(result.get("estimated_output_tokens", 0) or 0) for result in all_results)

    performance_metrics_by_task = {}
    retrieval_quality_by_task = {}
    retrieval_summaries = []
    for result in all_results:
        task_key = (
            f"{result['task_name']}_weighted_{result.get('weighted')}"
            f"_directed_{result.get('directed')}"
        )
        performance_metrics_by_task[task_key] = {
            "retrieval_time_seconds": float(result.get("retrieval_time", 0.0) or 0.0),
            "code_generation_time_seconds": float(result.get("code_generation_time", 0.0) or 0.0),
            "total_time_seconds": float(result.get("total_time", 0.0) or 0.0),
            "estimated_input_tokens": int(result.get("estimated_input_tokens", 0) or 0),
            "estimated_output_tokens": int(result.get("estimated_output_tokens", 0) or 0),
        }

        quality = result.get("retrieval_evaluation")
        if quality is None:
            continue
        retrieval_quality_by_task[task_key] = quality
        retrieval_summaries.append(quality)

    total_required = sum(item.get("required", 0) for item in retrieval_summaries)
    total_retrieved = sum(item.get("predicted", 0) for item in retrieval_summaries)
    total_hits = sum(item.get("hit", 0) for item in retrieval_summaries)
    macro_precision = (
        sum(item.get("precision", 0.0) for item in retrieval_summaries) / len(retrieval_summaries)
        if retrieval_summaries else 0.0
    )
    macro_recall = (
        sum(item.get("recall", 0.0) for item in retrieval_summaries) / len(retrieval_summaries)
        if retrieval_summaries else 0.0
    )
    macro_f1 = (
        sum(item.get("f1", 0.0) for item in retrieval_summaries) / len(retrieval_summaries)
        if retrieval_summaries else 0.0
    )
    micro_precision = total_hits / total_retrieved if total_retrieved else 0.0
    micro_recall = total_hits / total_required if total_required else 0.0
    micro_f1 = (
        2 * micro_precision * micro_recall / (micro_precision + micro_recall)
        if micro_precision + micro_recall else 0.0
    )

    evaluation_results.update({
        "model": model_name,
        "dataset": dataset,
        "top_k": top_k,
        "task_instance_percentage": task_instance_percentage,
        "sampling_seed": sampling_seed, #由于小样本实验采用随机抽样方法，因此设置随机种子，以保证实验结果的可复现性。
    })
    return evaluation_results


# main endpoint，执行图算法任务
def run_retagent_coding_experiment(
    model_name: str,
    dataset_version: str,
    config: Dict[str, Any],
    output_dir: Optional[Path] = None,
    max_correction_rounds: int = 3,
    max_instances: Optional[int] = None,
    task_filter: Optional[List[str]] = None,
    top_k: int = 3,
    task_instance_percentage: float = 100.0,
    sampling_seed: int = 42,
    composite_task: bool = False,
):
    """
    Run retrieval agent + coding agent experiment.

    Args:
        model_name: Name of LLM model
        dataset_version: Dataset version
        config: Dataset configuration from get_dataset_config()
        output_dir: Custom output directory
        max_correction_rounds: Maximum error correction iterations
        max_instances: Maximum test instances per task
        task_filter: List of specific task names to run
        task_instance_percentage: Percentage of each task group's instances to sample
        sampling_seed: Seed for a reproducible sample shared across top_k runs
        composite_task: Whether retrieval should select multiple documents for a composite task
    """
    print(f"\n{'='*70}")
    print(f"Retrieval Agent + Coding Agent Experiment")
    print(f"Model: {model_name}")
    print(f"Dataset: {config['label']}-{dataset_version.upper()}")
    print(f"{'='*70}\n")

    if not HAS_RETAGENT:
        print("✗ Retrieval agent not available")
        return

    # Initialize retrieval agent
    
    try:
        docs_repo_path = config.get("docs_repo", "data/networkx_graph_functions_docs.json")
        #访问检索答案
        retrieval_groundtruth = json.loads((project_root / "data" / "retrieval_groundtruth.json").read_text(encoding="utf-8"))

       # 创建大模型生成器 - 配置大模型类型
        llm_generator = create_code_generator(model_name)

        class RetrievalAgent:
            """Compatibility adapter around retrieve_doc()."""

            def __init__(self, llm_model, doc_path: str):
                self.llm_model = llm_model
                self.doc_path = doc_path
            #访问文档
            def retrieve(self, query: str, top_k: int = 3, retrieval_costs=None, composite_task: bool = False):
                docs = retrieve_doc(
                    doc_path=self.doc_path,
                    user_query=query,
                    llm_model=self.llm_model,
                    top_k=top_k, 
                    max_rounds=3,
                    composite_task=composite_task,
                    retrieval_costs=retrieval_costs,
                )
                if docs is None:
                    return []
                if isinstance(docs, str):
                    return [docs]
                return docs

        retrieval_agent = RetrievalAgent(llm_model=llm_generator, doc_path=docs_repo_path)
        print(f"✓ Retrieval agent initialized\n")
    except Exception as e:
        print(f"✗ Error initializing retrieval agent: {e}")
        return

    # Initialize LLM
    print(f"✓ LLM generator initialized: {model_name}\n")

    # Load dataset
    try:
        questions_data, graphs_data = config["load_data"](dataset_version)
        print(f"✓ Loaded {config['label']} dataset\n")
    except Exception as e:
        print(f"✗ Error loading dataset: {e}")
        return

    # Set up output directory
    if output_dir is None:
        model_short = model_name.split("/")[-1] if "/" in model_name else model_name
        output_dir = Path("LLM_generation_results") / config["output_base"] / "code_generation" / "retagent_codingagent" / dataset_version / model_short
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    all_results = []

    # Process each question group
    for group_idx, question_group in enumerate(questions_data):
        task_name = question_group['task_name']
        is_weighted = question_group['weighted']
        is_directed = question_group['directed']
        graph_instances = question_group['graph_data']

        if task_filter and task_name not in task_filter:
            continue

        print(f"\n{'='*60}")
        print(f"Task: {task_name}")
        print(f"{'='*60}\n")


        
        question_text = question_group.get('question', '')

        # Use agentic retrieval to get relevant docs
        try:
            retrieval_start = time.perf_counter()
            retrieval_costs = []

            #1. 检索文档
            retrieved_docs = retrieval_agent.retrieve(
                question_text,
                top_k=top_k,
                retrieval_costs=retrieval_costs,
                composite_task=composite_task,
            )
            #检索时间
            retrieval_time = time.perf_counter() - retrieval_start
            if not retrieved_docs:
                retrieved_docs = ["No documentation retrieved"]

        except Exception as e:

            retrieval_time = time.perf_counter() - retrieval_start
            print(f"⚠ Error in retrieval agent: {e}")
            retrieved_docs = ["Error in retrieval"]
            retrieval_costs = locals().get("retrieval_costs", [])

        # 2. 评估检索文档质量
        #TODO：为什么都是0？
        retrieval_evaluation = evaluate_retrieval_quality(retrieved_docs, task_name, retrieval_groundtruth)

        # 3. 计算检索词元消耗。
        estimated_input_tokens = sum(call.get("input_tokens", 0) for call in retrieval_costs)
        estimated_output_tokens = sum(call.get("output_tokens", 0) for call in retrieval_costs)

        # Load test case

        #4. 代码智能体 - 加载本地测试文件。如果本地存在，使用本地测试文件，如果没有，使用create_code_generation_prompt函数生成。
        test_case = load_test_case_from_file(
            test_case_path=config["test_case_path"],
            task_name=task_name,
            is_directed=is_directed,
            is_weighted=is_weighted
        )

        # Sample args，从图数据中取数据特征
        sample_args = graph_instances[0]['args'] if graph_instances else None

        # Create Code 生成 prompt
        prompt = create_code_generation_prompt(
            question_text=question_text,
            is_weighted=is_weighted,
            is_directed=is_directed,
            args=sample_args,
            retrieved_docs=retrieved_docs,
            retrieval_method="Retrieval Agent",
            test_case=test_case
        )

        # Generate code
        try:
            generation_start = time.perf_counter()
            response = llm_generator.generate(prompt)
            generation_time = time.perf_counter() - generation_start
            # 生成code代码
            code = extract_code_from_response(response)
        except Exception as e:
            generation_time = time.perf_counter() - generation_start
            print(f"✗ Error generating code: {e}")
            code = None

        # Sample the same deterministic subset for each top_k value so runs
        # remain comparable. Apply max_instances as an optional cap afterward.
        # 控制处理变量的百分比，避免每次跑全部graph_instances
        if task_instance_percentage < 100:
            sample_count = math.ceil(len(graph_instances) * task_instance_percentage / 100)
            sample_rng = random.Random(sampling_seed + group_idx)
            instances_to_process = sample_rng.sample(graph_instances, sample_count)
        else:
            instances_to_process = graph_instances
        if max_instances:
            instances_to_process = instances_to_process[:max_instances]

        
        task_results = {
            'task_name': task_name,
            'weighted': is_weighted,
            'directed': is_directed,
            'question_text': question_text,
            'generated_code': code,
            'top_k': top_k,
            'task_instance_percentage': task_instance_percentage,
            'sampling_seed': sampling_seed,
            'sampled_instance_count': len(instances_to_process),
            'retrieved_docs': retrieved_docs,
            'retrieved_docs_count': len(retrieved_docs),
            'retrieval_time': retrieval_time,
            'retrieval_evaluation': retrieval_evaluation,
            'estimated_input_tokens': estimated_input_tokens,
            'estimated_output_tokens': estimated_output_tokens,
            'code_generation_time': generation_time,
            'total_time': retrieval_time + generation_time,
            'predictions': []
        }

        correct_count = 0
        error_count = 0 

        # 开始处理实例。
        for inst_idx, instance in enumerate(tqdm(instances_to_process, desc=f"Processing {task_name}")):
            graph_id = instance['graph']
            args = instance['args']
            ground_truth = instance['answer']

            if graph_id not in graphs_data:

                error_count += 1 #graph_id不在图数据中，则计数
                task_results['predictions'].append({
                    'instance_id': inst_idx,
                    'graph_id': graph_id,
                    'ground_truth': ground_truth,
                    'error': 'Graph not found'
                })
                continue

            # graph可能是使用边列表的形式记录图数据
            edge_list = graphs_data[graph_id]['graph']

            # Execute code
            #TODO：执行代码检测
            try:
                result = execute_code_with_timeout(
                    code=code,
                    edge_list=edge_list,
                    args=args,
                    timeout_seconds=30
                )
                extracted_answer = parse_answer(result, ground_truth)
                is_correct, _ = compare_results_type_aware(extracted_answer, ground_truth)
                if is_correct:
                    correct_count += 1

            except Exception as e:
                error_count += 1
                extracted_answer = None
                is_correct = False

            task_results['predictions'].append({
                'instance_id': inst_idx,
                'graph_id': graph_id,
                'ground_truth': ground_truth,
                'extracted_answer': extracted_answer,
                'is_correct': is_correct
            })

        # Statistics
        total = len(instances_to_process)
        if total > 0:
            correct_rate = correct_count / total
            task_results['statistics'] = {
                'total_instances': total,
                'correct_count': correct_count,
                'correct_rate': correct_rate,
                'error_count': error_count, # 图数据未找到的个数
            }
            print(f"\n✓ Task complete: {correct_count}/{total} correct ({correct_rate*100:.1f}%)")

        all_results.append(task_results)

        # Save task results
        output_file = output_dir / f"{task_name}_results.json"
        save_dict_to_json(task_results, str(output_file))

    # Save combined results
    combined_output = output_dir / "all_results.json"
    save_dict_to_json({
        'results': all_results,
        'model': model_name,
        'dataset': dataset_version,
        'top_k': top_k,
        'task_instance_percentage': task_instance_percentage,
        'sampling_seed': sampling_seed,
    }, str(combined_output))
    print(f"\n✓ Results saved to: {combined_output}")

    # 3. Evaluate 评估所有实验结果

    evaluation_results = evaluate_experiment_results(
        all_results,
        model_name,
        dataset_version,
        top_k,
        task_instance_percentage,
        sampling_seed,
    )
    eval_output = output_dir / "evaluation_metrics.json"
    save_dict_to_json(evaluation_results, str(eval_output))
    print(f"✓ Evaluation metrics saved to: {eval_output}\n")


def run_topk_sensitivity(
    benchmark: str,
    model: str,
    dataset: str = "small",
    output_dir: Optional[Path] = None,
    max_correction_rounds: int = 3,
    max_instances: Optional[int] = None,
    task_instance_percentage: float = 100.0,
    sampling_seed: int = 42,
    tasks: Optional[List[str]] = None,
    top_k_values: Optional[List[int]] = None,
    skip_plots: bool = False,
    composite_task: Optional[bool] = None,
):

    #1. 读取配置参数
    if benchmark not in ("complexgraph", "gtools"):
        raise ValueError("benchmark must be 'complexgraph' or 'gtools'")
    if not 0 < task_instance_percentage <= 100:
        raise ValueError("task_instance_percentage must be greater than 0 and at most 100")

    top_k_values = list(top_k_values) if top_k_values is not None else [1, 2, 3, 4, 5]
    if not top_k_values or any(not isinstance(k, int) or isinstance(k, bool) or k < 1 for k in top_k_values):
        raise ValueError("top_k_values must contain positive integers")

    
    tasks = list(tasks) if tasks else None
    
    # 获取数据集、图算法文档的配置变量，例如存储位置、数据集名称
    config = get_dataset_config(benchmark, dataset)
    if composite_task is None:
        composite_task = dataset == "composite"

    # 创建实验结果归档路径
    archive_root = Path(output_dir).expanduser() if output_dir else Path.cwd() / "test_top_K"
    archive_root = archive_root.resolve()
    archive_root.mkdir(parents=True, exist_ok=True)

    # 配置实验结果文件夹命名格式
    timestamp = datetime.now().astimezone().strftime("%Y%m%d-%H%M")
    dataset_label = _slugify(config["label"])
    model_label = model
    if model_label.lower().startswith("deepseek"):
        model_label = "DeepSeek" + model_label[len("deepseek"):]
    model_label = _slugify(model_label)
    top_k_label = "-".join(str(value) for value in top_k_values)
    task_label = "+".join(tasks) if tasks else "all"
    task_label = _slugify(task_label)[:100]
    percentage_label = f"{task_instance_percentage:g}"
    run_name = (
        f"{timestamp}_{dataset_label}_{_slugify(dataset)}_{model_label}"
        f"_TopK-{top_k_label}_Tasks-{task_label}"
        f"_task_percentage-{percentage_label}%"
    )
    run_dir = archive_root / run_name
    suffix = 2
    while run_dir.exists():
        run_dir = archive_root / f"{run_name}_{suffix:02d}"
        suffix += 1
    run_dir.mkdir(parents=True, exist_ok=False)

    run_arguments = {
        "benchmark": benchmark,
        "model": model,
        "dataset": dataset,
        "output_dir": str(output_dir) if output_dir is not None else None,
        "max_correction_rounds": max_correction_rounds,
        "max_instances": max_instances,
        "task_instance_percentage": task_instance_percentage,
        "sampling_seed": sampling_seed,
        "tasks": tasks,
        "top_k_values": top_k_values,
        "skip_plots": skip_plots,
        "composite_task": composite_task,
    }
    run_config = {
        "started_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "invocation_mode": "manual_function_call",
        "arguments": run_arguments,
        "archive_root": str(archive_root),
        "run_dir": str(run_dir),
    }
    save_dict_to_json(run_config, str(run_dir / "run_config.json"))
    print(f"Experiment results will be saved to: {run_dir}")

    start_time = time.perf_counter()

    # 执行图算法任务
    for k in top_k_values:

        print(f"\n===== Running Top-K = {k} =====")

        run_retagent_coding_experiment(
            model_name=model,
            dataset_version=dataset,
            config=config,
            output_dir=run_dir / f"top_k_{k}",
            max_correction_rounds=max_correction_rounds,
            max_instances=max_instances,
            task_filter=tasks,
            top_k=k,
            task_instance_percentage=task_instance_percentage,
            sampling_seed=sampling_seed,
            composite_task=composite_task,
        )
    
    # 所有top_k_{k}任务完成的时间
    print(f"Total elapsed time: {(time.perf_counter() - start_time)/60:.2f} minutes")
    
    if not skip_plots:
        from pathlib import Path as _Path
        import subprocess
        plotting_script = _Path(__file__).resolve().with_name("plot_topk_sensitivity.py")
        subprocess.run([sys.executable, str(plotting_script), "--results_dir", str(run_dir)], check=True)


if __name__ == "__main__":


    
    # 1. composite任务
    run_topk_sensitivity(
        benchmark="complexgraph",
        model="deepseek-chat",
        dataset="composite",
        top_k_values=[1,2,3,4,5],
        tasks=[
            "clustering_and_shortest_path",
            "highest_clustered_node_in_shortest_path",
            "flow_aware_local_clustering_among_cc",
        ],
        task_instance_percentage=100,
        sampling_seed=42,
        composite_task = True
    )

    # 2. simple 任务

    # #2.1 simpel - small 任务
    # simple_tasks = [
    # "shortest_path_length",
    # "maximum_flow",
    # "clustering",
    # "connected_components",
    # "is_bipartite",
    # ]

    # run_topk_sensitivity(
    # benchmark="complexgraph",
    # model="deepseek-chat",
    # dataset="small",
    # top_k_values=[1, 2, 3, 4, 5],
    # tasks=simple_tasks,
    # task_instance_percentage=100,
    # sampling_seed=42,
    # composite_task=False,
    # )

    #2.2 simple - large 任务

    # run_topk_sensitivity(
    # benchmark="complexgraph",
    # model="deepseek-chat",
    # dataset="large",
    # top_k_values=[1, 2, 3, 4, 5],
    # tasks=simple_tasks,
    # task_instance_percentage=100,
    # sampling_seed=42,
    # composite_task=False,
    # )
