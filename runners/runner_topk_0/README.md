# Top-k = 0：无检索代码生成实验

本目录独立运行 ComplexGraph 基线，不导入或调用检索智能体，不向模型提供 NetworkX 检索文档。题目、图属性、参数格式及 NetworkX 使用要求仍保留；生成的代码由本地 NetworkX 等依赖执行。

从项目根目录运行：

直接运行时使用 `run_topk_0.py` 文件底部 `if __name__ == '__main__'` 中的配置。默认选择五个 simple-small 任务，每个任务组最多运行 5 个图实例；将 `max_instances` 改为 `None` 可使用按比例抽样后的全部实例。`top_k` 固定为 0。

```bash
.venv/bin/python runners/runner_topk_0/run_topk_0.py
```

也可通过命令行指定参数；提供命令行参数时，使用命令行配置：

```bash
.venv/bin/python runners/runner_topk_0/run_topk_0.py \
  --model deepseek-chat --dataset small \
  --tasks shortest_path_length maximum_flow clustering connected_components is_bipartite \
  --task-instance-percentage 100 --sampling-seed 42
```

`--dataset` 支持 `small`、`large`、`composite`；`--tasks` 省略时运行全部任务。可用 `--max-instances 5` 先做小样本检查，`--output-dir` 可指定结果根目录。small 数据集图文件较大，即使指定小样本，现有 JSON 格式仍需要先将图文件全部加载到内存。`COMPLEXGRAPH_BASE_PATH` 可指定数据集根目录。模型接口支持 DeepSeek 和 OpenAI 的模型名；分别使用 `DEEPSEEK_API_KEY` 或 `OPENAI_API_KEY`，从项目根目录 `.env` 或环境变量读取。真实运行会调用模型 API。

默认结果保存在本目录的 `results/<时间>_<数据集>_top_k_0/`：

- `run_config.json`：配置和无检索标记。
- `all_results.json`：每个问题组的提示词、代码、耗时、每个图实例的预测和错误。
- `evaluation_metrics.json`：总体准确率（百分数）、每任务正确率（0–1）、错误数和耗时；token 由接口返回，缺失时为 null。

代码生成一次对应一个任务组，随后对抽取的所有实例运行该代码。`retrieval_time=0` 表示未执行检索，而非一次检索的实测耗时。实验耗时不包含模型客户端初始化、数据集加载和最终结果写入；生成耗时和执行耗时分别统计。比较规则与原 runner 的 `parse_answer` 和 `compare_results_type_aware` 一致，以便对照历史结果，但其宽松数值比较及格式处理可能影响精度。

与 top_k=1、2、3 比较时，请使用相同模型、数据集、任务和抽样设置。原实验的 top_k 表示每层检索候选类别的宽度，不代表最终文档数；历史结果的评估、生成配置、计时范围及提示词也需要核对后再解释差异。模型调用可能波动，建议重复实验。

检查：

```bash
.venv/bin/python -m unittest runners.runner_topk_0.test_baseline
```
