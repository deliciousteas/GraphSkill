"""Run a ComplexGraph code-generation baseline without retrieval."""
import argparse
import sys
import time
from datetime import datetime
from pathlib import Path

# Support both direct script execution and python -m.
if __package__:
    from .answer_parser import parse_answer
    from .code_execution import extract_code_from_response, execute_code_with_timeout, compare_results_type_aware
    from .code_generator import create_code_generator
    from .data_loader import load_complexgraph_data, sample_instances
    from .evaluation import evaluate_results
    from .prompts import create_code_generation_prompt
    from .result_io import save_json
else:
    from answer_parser import parse_answer
    from code_execution import extract_code_from_response, execute_code_with_timeout, compare_results_type_aware
    from code_generator import create_code_generator
    from data_loader import load_complexgraph_data, sample_instances
    from evaluation import evaluate_results
    from prompts import create_code_generation_prompt
    from result_io import save_json


def run_topk_0_experiment(model='deepseek-chat', dataset='small', tasks=None,
                          task_instance_percentage=100, sampling_seed=42,
                          max_instances=None, output_dir=None, generator=None):
    if not 0 < task_instance_percentage <= 100:
        raise ValueError('task_instance_percentage must be greater than 0 and at most 100')
    if max_instances is not None and (isinstance(max_instances, bool) or not isinstance(max_instances, int) or max_instances < 1):
        raise ValueError('max_instances must be a positive integer')
    questions, graphs = load_complexgraph_data(dataset)
    available = {g['task_name'] for g in questions}
    if tasks and set(tasks) - available:
        raise ValueError(f'Unknown tasks for {dataset}: {sorted(set(tasks) - available)}')
    generator = generator if generator is not None else create_code_generator(model)
    root = Path(output_dir).expanduser().resolve() if output_dir else Path(__file__).resolve().parent / 'results'
    root.mkdir(parents=True, exist_ok=True)
    run_dir = root / f"{datetime.now().strftime('%Y%m%d-%H%M%S-%f')}_{dataset}_top_k_0"
    run_dir.mkdir()
    config = {'model': model, 'dataset': dataset, 'tasks': tasks,
              'task_instance_percentage': task_instance_percentage, 'sampling_seed': sampling_seed,
              'max_instances': max_instances, 'top_k': 0, 'retrieval_method': 'none',
              'started_at': datetime.now().astimezone().isoformat(timespec='seconds')}
    save_json(run_dir / 'run_config.json', config)
    start = time.perf_counter()
    results = []
    for group_index, group in enumerate(questions):
        task = group['task_name']
        if tasks and task not in tasks:
            continue
        instances = group['graph_data']
        selected = sample_instances(instances, task_instance_percentage, sampling_seed, group_index, max_instances)
        prompt = create_code_generation_prompt(group.get('question', ''), group['weighted'], group['directed'],
                                               instances[0]['args'] if instances else None)
        generation_start = time.perf_counter()
        generation_error = None
        generation = {}
        try:
            generation = generator.generate(prompt)
            if isinstance(generation, str):
                generation = {'text': generation}
            code = extract_code_from_response(generation['text'])
            if not code:
                raise ValueError('Model returned empty code')
        except Exception as exc:
            code = None
            generation_error = f'{type(exc).__name__}: {exc}'
        generation_time = time.perf_counter() - generation_start
        result = {'task_name': task, 'weighted': group['weighted'], 'directed': group['directed'],
                  'question_text': group.get('question', ''), 'prompt': prompt, 'generated_code': code,
                  'generation_error': generation_error, 'top_k': 0, 'retrieval_method': 'none',
                  'retrieved_docs': [], 'retrieved_docs_count': 0, 'retrieval_time': 0.0,
                  'sampling_seed': sampling_seed, 'task_instance_percentage': task_instance_percentage,
                  'sampled_instance_count': len(selected), 'code_generation_time': generation_time,
                  'generation_input_tokens': generation.get('input_tokens'),
                  'generation_output_tokens': generation.get('output_tokens'), 'predictions': []}
        execution_start = time.perf_counter()
        for i, instance in enumerate(selected):
            graph_id, truth = instance['graph'], instance['answer']
            prediction = {'instance_id': i, 'graph_id': graph_id, 'args': instance['args'],
                          'ground_truth': truth, 'is_correct': False}
            try:
                if generation_error:
                    raise RuntimeError(f'Code generation failed: {generation_error}')
                if graph_id not in graphs:
                    raise KeyError(f'Graph not found: {graph_id}')
                raw = execute_code_with_timeout(code, graphs[graph_id]['graph'], instance['args'], timeout_seconds=30)
                answer = parse_answer(raw, truth)
                correct, reason = compare_results_type_aware(answer, truth)
                prediction.update(extracted_answer=answer, is_correct=correct, comparison_reason=reason)
            except Exception as exc:
                prediction.update(extracted_answer=None, error=f'{type(exc).__name__}: {exc}')
            result['predictions'].append(prediction)
        result['execution_time'] = time.perf_counter() - execution_start
        result['statistics'] = evaluate_results([result])['task_metrics'][f"{task}_weighted_{group['weighted']}_directed_{group['directed']}"]
        results.append(result)
        print(f"{task} (weighted={group['weighted']}, directed={group['directed']}): {result['statistics']['correct_count']}/{len(selected)}")
    metrics = evaluate_results(results)
    metrics['model'], metrics['dataset'] = model, dataset
    metrics['performance_metrics']['experiment_elapsed_time_seconds'] = time.perf_counter() - start
    save_json(run_dir / 'all_results.json', {'results': results, **config})
    save_json(run_dir / 'evaluation_metrics.json', metrics)
    print(f'Results saved to {run_dir}')
    return run_dir


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', default='deepseek-chat')
    parser.add_argument('--dataset', choices=['small', 'large', 'composite'], default='small')
    parser.add_argument('--tasks', nargs='+')
    parser.add_argument('--task-instance-percentage', type=float, default=100)
    parser.add_argument('--sampling-seed', type=int, default=42)
    parser.add_argument('--max-instances', type=int)
    parser.add_argument('--output-dir', type=Path)
    args = parser.parse_args()
    run_topk_0_experiment(model=args.model, dataset=args.dataset, tasks=args.tasks,
                          task_instance_percentage=args.task_instance_percentage,
                          sampling_seed=args.sampling_seed, max_instances=args.max_instances,
                          output_dir=args.output_dir)


if __name__ == '__main__':
    # 直接运行时，可以在这里手动修改实验配置。
   
    simple_tasks = [
        'shortest_path_length',
        'maximum_flow',
        'clustering',
        'connected_components',
        'is_bipartite',
    ]

    if len(sys.argv) > 1:
        # 指定命令行参数时，使用命令行配置。
        main()
    else:
        run_topk_0_experiment(
            model='deepseek-chat',
            dataset='small',
            tasks=simple_tasks,
            task_instance_percentage=100,
            sampling_seed=42,
            output_dir=None,
        )
