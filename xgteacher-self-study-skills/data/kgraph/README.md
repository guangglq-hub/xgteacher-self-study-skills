# 图谱数据来源

本目录的数据改编自 **K12-KGraph**：

- 作者：Hao Liang 等（北京大学 PKU-DCAI 团队）
- 项目：https://github.com/haolpku/K12-KGraph
- 数据集：https://huggingface.co/datasets/lhpku20010120/K12-KGraph
- 论文：K12-KGraph: A Curriculum-Aligned Knowledge Graph for Benchmarking and Training Educational LLMs（NeurIPS 2026 Evaluations & Datasets Track）
- 许可：**CC BY-NC-SA 4.0**（署名—非商业性使用—相同方式共享），全文见 [LICENSE](LICENSE)

## 我们做的改动

由 `tools/build_kgraph.py` 从原始数据生成：

- 只保留数学、物理、化学、生物的学科图谱和课后习题；未包含 K12-Bench、K12-Train。
- 一条边对应多个知识点的写法展开成多条边。
- 删除 6 个名字为空的习题节点（一年级上册数学）。
- 断开 3 处成环的关系（化学：2 处先修互环、1 处上下位成环）。
- 删除 119 条"以后学期的知识是以前学期知识的先修"的关系（视为数据噪声）。
- 去掉关系上的教材原文出处（evidence）和页码字段；别名、例子统一成列表。
- 课后习题标注的知识点名字对到知识点编号。

本目录数据按 CC BY-NC-SA 4.0 发布，不可用于商业目的。
