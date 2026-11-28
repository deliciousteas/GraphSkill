# Do graph understanding task has retrieve requirement？
GraphSkills论文 采用固定的 top_k(k = 3) 参数进行文档检索。
然而，不同复杂度的图推理任务可能具有不同的算法知识需求。
- 对于简单任务，较大的 top_k 可能增加词元消耗成本。
- 对于复杂任务，较小的top_k 可能遗漏关键算法知识块，降低检索质量。

因此，我们提出以下问题：

RQ1： top_k 的取值大小是否影响图理解任务的准确率？
RQ2： 如何根据图推理任务的算法知识需求，选择合适的检索策略，在保持生成准确率的同时降低词元消耗？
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
