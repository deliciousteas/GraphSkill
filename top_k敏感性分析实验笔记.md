## top_k 敏感性分析实验

## 研究问题
图理解 
什么是top_k？ GraphSkill在文档中的最大检索数量。

## 研究动机
GraphSkill 采用固定的 top_k(k = 3) 参数进行文档检索。
然而，不同复杂度的图推理任务可能具有不同的算法知识需求。
- 对于简单任务，较大的 top_k 可能增加词元消耗成本。
- 对于复杂任务，较小的top_k 可能遗漏关键算法知识块，降低检索质量。

因此，我们提出以下问题：

RQ1： top_k 的取值大小是否影响GraphSkill数据集的答案准确率？
RQ2： 如何根据图推理任务的算法知识需求，动态调整 Top K，在保持生成准确率的同时降低词元消耗？
## 实验设计
top_K 取值：{1、2、3、4、5}
数据集：complexGraph数据集。根据完成图推理任务所需的图算法数量，将任务划分为简单任务和复杂任务。
- 简单任务： 仅需一种图算法即可完成的任务。
- 复杂任务： 需要组合使用两种及以上图算法才能完成的任务。
评价指标：

检索准确性：
- 召回率：正确检索内容占任务所需文档总数（Ground Truth）的比例。
- 准确率：正确检索文档数占实际检索文档总数（Retrieved Documents）的比例。
- F1指标：综合衡量文档检索的覆盖率与精确率。
生成质量：
- 准确率：图推理结果与标准答案是否一致。
效率：
- 检索时间(retrieval_time)：
- 代码生成时间(code_generation_time)：
- 总时间(total_time)：
成本：
- 词元消耗量：输入词元消耗量(estimated_input_tokens)、输出词元消耗量(estimated_output_tokens)

## 实验结果

### complexgraph - Single - large 任务实验结果

ComplexGraph 包含 76 类图推理任务，完整测试预计需要超过一天。
因此，本次预实验从基本图计算、局部拓扑和整体拓扑三个维度，选取 shortest_path_length、maximum_flow、clustering、connected_components 和 is_bipartite 五类代表性任务。

此外，实验选取 Small 和 Large 两种图规模，评估图规模对图推理性能的影响。本节首先分析 Single-Large 数据集的实验结果。

1. 检索质量。connected_components 和 maximum_flow 两类任务在检索指标均为 0 的情况下，仍取得了 100% 的生成准确率。这表明预定义算法文档的检索命中情况与最终图推理正确性并不完全一致，模型可能利用已有知识或其他求解策略完成任务。
2. 生成质量。五类任务均在 top_k = 1 时取得 100% 的生成准确率，表明 DeepSeek 在所选单算法任务上具有较高的代码生成正确率。然而，现有实验尚不能区分模型自身能力与检索增强策略对生成结果的贡献。
3. 执行效率。检索时间总体随 top_k 增加而上升，成为总耗时增长的主要来源。相比之下，代码生成时间变化较小，基本维持在 1 秒左右。
4. 词元成本。词元消耗量总体随 top_k 增加而上升，表明扩大检索数量通常会增加模型调用成本。

综合来看，top_k = 1 在五类任务中均达到最高生成准确率，同时具有较低的检索时间与词元消耗量。 因此，在本次 Single-Large 预实验中，top_k = 1 具有较好的综合表现。

#### 1. clustering
| 评价维度 | 具体指标 | K=1 | K=2 | K=3 | K=4 | K=5 |
|:---|:---|---:|---:|---:|---:|---:|
| 检索质量 | 精确率 |**1.00** | 1.00 | 1.00 | 1.00 | 1.00 |
| 检索质量 | 召回率 |**1.00** | 1.00 | 1.00 | 1.00 | 1.00 |
| 检索质量 | F1分数 | **1.00**| 1.00 | 1.00 | 1.00 | 1.00 |
| 生成质量 | 准确率 | **1.00** | 1.00 | 1.00 | 1.00 | 1.00 |
| 效率 | 检索时间（秒） | **2.01** | 8.69 | 17.77 | 25.89 | 31.34 |
| 效率 | 代码生成时间（秒） | 1.08 | 0.81 | 0.71 | 0.75 | 0.80 |
| 效率 | 总耗时（秒） | 3.08 | 9.50 | 18.49 | 26.64 | 32.14 |
| 成本 | 词元消耗量（个） | **3314** | 4863 | 7018 | 9463 | 13943 |

#### 2. connected_components

| 评价维度 | 具体指标 | K=1 | K=2 | K=3 | K=4 | K=5 |
|:---|:---|---:|---:|---:|---:|---:|
| 检索质量 | 精确率 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| 检索质量 | 召回率 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| 检索质量 | F1分数 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| 生成质量 | 准确率 |**1.00** | 1.00 | 1.00 | 1.00 | 1.00 |
| 效率 | 检索时间（秒） |**3.01** | 11.29 | 9.32 | 40.52 | 54.97 |
| 效率 | 代码生成时间（秒） | 0.95 | 0.93 | 1.23 | 0.79 | 0.61 |
| 效率 | 总耗时（秒） | **3.97** | 12.22 | 10.55 | 41.31 | 55.58 |
| 成本 | 词元消耗量（个） | **3482** | 6991 | 6067 | 23529 | 29666 
#### 3. is_bipartite

| 评价维度 | 具体指标 | K=1 | K=2 | K=3 | K=4 | K=5 |
|:---|:---|---:|---:|---:|---:|---:|
| 检索质量 | 精确率 | **1.00**  | 1.00 | 1.00 | 0.00 | 0.50 |
| 检索质量 | 召回率 | **1.00** | 1.00 | 1.00 | 0.00 | 0.66 |
| 检索质量 | F1分数 |**1.00**  | 1.00 | 1.00 | 0.00 | 0.57 |
| 生成质量 | 准确率 | **1.00**  | 1.00 | 1.00 | 0.00 | 1.00 |
| 效率 | 检索时间（秒） | **3.30** | 10.11 | 21.11 | 7.03 | 11.40 |
| 效率 | 代码生成时间（秒） | 0.87 | 0.77 | 0.96 | 0.69 | 0.93 |
| 效率 | 总耗时（秒） | 4.17 | 10.88 | 22.07 | 7.72 | 12.38 |
| 成本 | 词元消耗量（个） | **3910** | 7421 | 15758 | 6167 | 9441 |

#### 4. maximum_flow

| 评价维度 | 具体指标 | K=1 | K=2 | K=3 | K=4 | K=5 |
|:---|:---|---:|---:|---:|---:|---:|
| 检索质量 | 精确率 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| 检索质量 | 召回率 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| 检索质量 | F1分数 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| 生成质量 | 准确率 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| 效率 | 检索时间（秒） | **3.52** | 15.57 | 20.44 | 30.24 | 32.07 |
| 效率 | 代码生成时间（秒） | 1.12 | 1.08 | 0.84 | 1.02 | 0.84 |
| 效率 | 总耗时（秒） | 4.64 | 16.65 | 21.28 | 31.26 | 32.92 |
| 成本 | 词元消耗量（个） | **4400** | 11128 | 15489 | 22207 | 27472 |

#### 5. shortest_path_length

| 评价维度 | 具体指标 | K=1 | K=2 | K=3 | K=4 | K=5 |
|:---|:---|---:|---:|---:|---:|---:|
| 检索质量 | 精确率 |**1.00** | 1.00 | 1.00 | 1.00 | 1.00 |
| 检索质量 | 召回率 | **1.00** | 1.00 | 1.00 | 1.00 | 1.00 |
| 检索质量 | F1分数 |**1.00** | 1.00 | 1.00 | 1.00 | 1.00 |
| 生成质量 | 准确率 |**1.00** | 1.00 | 1.00 | 1.00 | 1.00 |
| 效率 | 检索时间（秒） | **2.53** | 14.05 | 19.90 | 32.01 | 38.84 |
| 效率 | 代码生成时间（秒） | 1.32 | 1.27 | 1.24 | 1.15 | 0.82 |
| 效率 | 总耗时（秒） | 3.85 | 15.33 | 21.13 | 33.16 | 39.66 |
| 成本 | 词元消耗量（个） | **3452** | 7421 | 8749 | 15562 | 23214 |



### complexgraph - Composite任务实验结果

本实验选取三类代表性组合型图推理任务，评估大语言模型组合不同图算法完成复杂图推理任务的能力。具体如下：

clustering_and_shortest_path：该任务涉及局部聚类系数计算、最短路径分析2类算法。
flow_aware_local_clustering_among_cc：该任务涉及最大流计算和局部聚类系数计算2类算法。
highest_clustered_node_in_shortest_path：该任务涉及最短路径分析、局部聚类系数计算2类算法。
1. 生成质量
不同组合型任务的生成准确率存在明显差异。flow_aware_local_clustering_among_cc 的准确率在 top_k = 3 时首次达到 100%，而 highest_clustered_node_in_shortest_path 在所有 Top K 下均保持 100% 的准确率。然而，clustering_and_shortest_path 在所有 Top K 下的准确率均为 0。
2. 检索质量
不同组合型任务的最佳检索数量存在差异。flow_aware_local_clustering_among_cc 在 top_k = 3 时取得最高 F1 分数（0.80），而 highest_clustered_node_in_shortest_path 在 top_k = 2 时取得最高 F1 分数（1.00）。
相比之下，clustering_and_shortest_path 在 top_k = 1 时取得最高 F1 分数（0.67），而在 top_k = 2–4 时降至 0。上述结果表明，检索质量并未随 Top K 增加而持续提高，额外检索内容可能引入无关信息，但具体原因仍需验证。
3. 执行效率
组合型任务的检索时间和总耗时总体随 Top K 增加而上升。相比之下，代码生成时间变化较小，主要集中在 1–3 秒。
4. 词元成本
组合型任务的词元消耗量总体高于所选单算法任务，并呈现随 Top K 增加而上升的趋势。

综合来看，不同组合型任务的最佳检索质量对应不同的 Top K，尚不存在统一的最优参数。 此外，检索质量的提高不一定带来生成准确率的同步提升。

#### 1. clustering_and_shortest_path

| 评价维度 | 具体指标 | K=1 | K=2 | K=3 | K=4 | K=5 |
|:---|:---|---:|---:|---:|---:|---:|
| 检索质量 | 精确率 | **1.00** | 0.00 | 0.00 | 0.00 | 0.25 |
| 检索质量 | 召回率 | **0.50** | 0.00 | 0.00 | 0.00 | 0.50|
| 检索质量 | F1分数 | **0.67** | 0.00 | 0.00 | 0.00 | 0.33 |
| 生成质量 | 准确率 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| 效率 | 检索时间（秒） | 13.91 | 24.71 | 25.50 | 35.10 | 40.93 |
| 效率 | 代码生成时间（秒） | 2.99 | 1.81 | 1.74 | 1.71 | 1.58 |
| 效率 | 总耗时（秒） | 16.91 | 26.52 | 27.25 | 36.81 | 42.52 |
| 成本 | 词元消耗量（个） | 13877 | 17510 | 18024 | 21926 | 26205 |

#### 2. flow_aware_local_clustering_among_cc

| 评价维度 | 具体指标 | K=1 | K=2 | K=3 | K=4 | K=5 |
|:---|:---|---:|---:|---:|---:|---:|
| 检索质量 | 精确率 | 1.00  | 1.00  |**1.00** | 0.00 | 0.50 |
| 检索质量 | 召回率 | 0.33 | 0.33 | **0.66** | 0.00 | 0.66 |
| 检索质量 | F1分数 | 0.50 | 0.50 | **0.80** | 0.00 | 0.57 |
| 生成质量 | 准确率 | 0.55 | 0.55 | **1.00** | 1.00 | 1.00 |
| 效率 | 检索时间（秒） | 17.00 | 32.36 | 26.27 | 39.42 | 58.22 |
| 效率 | 代码生成时间（秒） | 1.71 | 1.59 | 2.08 | 2.67 | 2.25 |
| 效率 | 总耗时（秒） | 18.72 | 33.95 | 28.35 | 42.10 | 60.47 |
| 成本 | 词元消耗量（个） | 14046 | 20062 | 20996 | 30220 | 40747 |

#### 3. highest_clustered_node_in_shortest_path

| 评价维度 | 具体指标 | K=1 | K=2 | K=3 | K=4 | K=5 |
|:---|:---|---:|---:|---:|---:|---:|
| 检索质量 | 精确率 | 1.00 | **1.00**| 0.00 | 0.00 | 0.50 |
| 检索质量 | 召回率 | 0.50 | **1.00**| 0.00 | 0.00 | 0.66 |
| 检索质量 | F1分数 | 0.67 | **1.00** | 0.00 | 0.00 | 0.57 |
| 生成质量 | 准确率 | 1.00 |**1.00** | 1.00 | 1.00 | 1.00 |
| 效率 | 检索时间（秒） | 4.39 | 13.67 | 20.96 | 32.33 | 53.57 |
| 效率 | 代码生成时间（秒） | 1.31 | 1.50 | 1.41 | 1.56 | 1.56 |
| 效率 | 总耗时（秒） | 5.70 | 15.17 | 22.36 | 33.89 | 55.14 |
| 成本 | 词元消耗量（个） | 14046 | 7414 | 20996 | 17481 | 25863 |

## 实验结果总结

核心结论：固定 Top K 难以同时适应不同图推理任务的知识需求。
实验发现，部分任务在较小 Top K 下即可取得较高准确率，继续增加检索数量主要增加时间与词元成本；部分组合型任务则通过增加检索数量改善生成准确率。然而，最优 Top K 并不随任务复杂度单调增加。

1. Top K 对图推理准确率的影响具有任务依赖性。
Single-Large 五类任务在 K=1 时均达到 100% 的准确率，增加 Top K 未带来进一步提升。相比之下，Composite 任务的准确率变化存在差异，部分任务受益于增加检索数量，部分任务始终保持不变或无法正确求解。
2. 不同任务的最优 Top K 存在差异，固定检索数量难以兼顾性能与成本。
Single-Large 任务在 K=1 时具有较好的综合表现，而不同 Composite 任务的最佳检索质量分别出现在 K=1、K=2 和 K=3。这表明固定 Top K 难以适应所有任务的算法知识需求，为动态调整检索数量提供了初步依据。
3. 检索质量与生成质量并不完全一致。
部分任务在检索指标为 0 时仍取得正确答案，而部分任务在检索质量提高后仍无法正确求解。这说明预定义文档的检索命中情况不能完全解释下游图推理表现，仍需分析检索内容与实际求解过程的关系。




## 实验思考

GraphSkill 利用图算法文档的层次结构，通过多轮自上而下的检索获取相关算法知识。然而，其检索过程采用固定的 top_k 和最大检索轮次，难以根据不同图推理任务的知识需求动态调整检索范围。较小的 top_k 可能遗漏必要的算法知识，而较大的 top_k 则可能引入冗余文档，增加检索成本。

引导出问题，如何在不需要训练的条件下，估算特定查询问题和一组文档上下文中所需要检索的最佳数量？

我们的策略：结合层次语义索引与相似度分布，自适应调整每层检索范围
文档相似度分布能否有效反映图推理任务所需的算法知识数量？

将其嵌入到向量中。
利用相似度指标对分块向量排序，找到相邻文档相似度下降幅度最大的位置做切分，根据相似度分布自适应确定。基于分布的自适应阈值策略，根据相似度分布动态调整检索范围，平衡准确率与计算效率。
策略1：全层语义检索
在文档树的每一层，根据候选节点的语义相似度分布动态确定检索数量。
可以补充，候选数量过少，添加固定K
策略2：关键词引导的层次语义自适应检索
第一层使用关键词匹配筛选候选类别，后续层使用语义相似度与 Adaptive-k 动态选择节点。


对于复杂难的任务：
Shifting from Ranking to Set Selection for Retrieval Augmented Generation
Hierarchical Abstract Tree for Cross-Document Retrieval Augmented Generation

## 代码执行

GraphSkill 采用自上而下和早期剪枝的层级目录检索策略。
检索智能体根据用户问题与目录描述，逐层深入层级化文档树，并对与问题描述无关的图算法内容提前剪枝删除。

```

Algorithm 1  Multi-Round Document Retrieval
────────────────────────────────────────────────────────
Input:  doc_path, user_query, llm_model, max_depth,
        top_k, max_rounds, llm_descision, composite_task
Output: retrieved_docs

1:  explored_initial_categories ← []

    // 多轮检索：最多执行 max_rounds 轮
2:  for round_number ← 0 to max_rounds - 1 do

        // 执行单轮分层检索，返回已选目录和目标文档
3:      first_level_categories, retrieved_docs ←
          traverse_documentation_one_round(
              doc_path, user_query, llm_model,
              explored_initial_categories, max_depth,
              top_k, llm_descision, composite_task)

        // 检索成功：提前终止并返回目标文档
4:      if retrieved_docs is not None and retrieved_docs != "None" then
5:          return retrieved_docs

        // 检索失败：记录已探索的顶层目录，避免后续重复探索
6:      last_attempted_categories ← first_level_categories
7:      explored_initial_categories.extend(last_attempted_categories)

        // 无剩余可探索目录：提前终止
8:      if not last_attempted_categories or
           set(explored_initial_categories) >=
           set(load_documentation_repo(doc_path)) then
9:          return None

    // 达到最大检索轮次，仍未找到目标文档
10: return None
────────────────────────────────────────────────────────

```

```

Algorithm 2  Layer-wise Documentation Traversal
────────────────────────────────────────────────────────
Input:  doc_path, user_query, llm_model,
        explored_initial_categories, max_depth,
        top_k, llm_decision, composite_task
Output: first_level_categories, selected_docs

    // Step 1: 加载文档，提取顶层目录及描述
1:  documentation ← load_documentation_repo(doc_path)
2:  category_names, category_descriptions ←
        extract_categories_and_descriptions(documentation)

    // Step 2: 初次检索直接选择目录，后续轮次排除已探索目录
3:  if len(explored_initial_categories) == 0 then
4:      initial_category_choices ← retrieve_documentation_chapter(
            query=user_query, openai_model=llm_model,
            chapters_and_descs=category_descriptions,
            top_k=top_k, llm_descision=llm_decision)
5:  else
6:      initial_category_choices ← retrieve_documentation_chapter(
            query=user_query, openai_model=llm_model,
            chapters_and_descs=category_descriptions,
            explored_choices=explored_initial_categories,
            top_k=top_k, llm_descision=llm_decision)

    // Step 3: 初始化目录遍历状态
7:  first_level_categories ← initial_category_choices
8:  normalized_choices ← [[normalize_text(choice.strip())
        for choice in initial_category_choices]]
9:  current_menus ← [documentation]
10: current_choices ← normalized_choices
11: collected_docstrings ← []; current_depth ← 0

    // Step 4: 自上而下逐层遍历文档目录
12: while True do
13:     remaining_choices ← [choice for choice in current_choices
            if choice is not None]

        // 无剩余目录：从已收集的文档中筛选最相关内容
14:     if len(remaining_choices) == 0 then
15:         selected_docs ← select_best_docstring_from_collected(
                user_query, llm_model, collected_docstrings,
                composite_task=composite_task)

            // 筛选失败返回 None，成功返回目标文档
16:         if not selected_docs or selected_docs == "None" then
17:             return (first_level_categories or []), None
18:         return (first_level_categories or []), selected_docs

        // 超过最大遍历深度：抛出异常
19:     if max_depth is not None and current_depth >= max_depth then
20:         raise RecursionError

        // Step 4a: 提取当前选中目录下的子节点
21:     children ← collect_children_from_current_level(
            current_menus, current_choices)

        // Step 4b: 根据 top_k 选择下层目录并收集文档内容
22:     next_menus, next_choices ← process_children_for_next_level(
            children=children, user_query=user_query,
            llm_model=llm_model, top_k=top_k,
            llm_decision=llm_decision,
            collected_docstrings=collected_docstrings)

        // Step 4c: 更新目录与深度，进入下一层
23:     current_menus, current_choices ← next_menus, next_choices
24:     current_depth ← current_depth + 1
────────────────────────────────────────────────────────

```

只有retrieve_documentation_chapter函数的top_k是默认为3，其他的top_k是可以传递的。

所以，max_depth是一个轮次保护，这个可以保留。
关键的是top_k和

整体逻辑不是很清晰，不可追溯，不可判断