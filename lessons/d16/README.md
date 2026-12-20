# D16　先审计样本，再比较两条路线

## 自己打开代码并编写

本课不是选择器式学习。先读完本页，再在 VSCode 文件树中打开学生代码：`work/d16/task.py`。按照本页“代码阅读顺序”自己补齐函数、保存并观察编译器提示。

Python 课完成一轮修改后，在仓库根目录运行：

```powershell
py -3 work/d16/task.py
```

输出路径和要观察的文件写在本页“结果文件路径”。每次修改一个小点，运行一次，再把预测、实际和差异记入 `work/d16/notes.md`。

完成自己的版本后，再打开参考源码 [`solution/solution.py`](solution/solution.py) 对照。参考源码用于复盘，不是开始学习时要先看的文件。

## 问题背景

在比较 RGB 传统法与 RGB-D 模型前审查样本键、来源、分组、标签、深度和真实留出隔离。

## 核心原理与公式

以稳定样本 ID 做 join；两路逐行排序不构成配对。相邻帧/同工件跨 split 会造成信息泄漏。

## 输入与输出

**输入**：复制的 manifest，字段 id/group_id/source/split/rgb/depth/mask/true_label；原深度文件和配准信息；异常夹具。

**输出**：audit.json、dev.csv、holdout.csv、exceptions.csv；共同可评估 ID 清单和缺项统计。

## 六个学习阶段

### 1. 00–20 分钟

复制一份清单用于练习，保留原数据只读。逐行检查 `id、group_id、source、split、rgb、depth、mask、true_label`。明确每行是一张图。如果多张图对应同一工件，另保留工件 ID。

### 2. 20–40 分钟

按 ID 校验配对，不要用两个排序后的文件夹直接逐项拼接。故意删除一条深度记录、重复一个 ID，确认工具能列出准确的问题行。

### 3. 40–60 分钟

用 `IMREAD_UNCHANGED` 检查原始深度的位深、通道、无效值和范围。检查 RGB 与深度的空间配准信息。相同分辨率不能单独证明二者已对齐。

### 4. 60–80 分钟

确认训练、调参、留出之间是否存在批次重叠、相邻钢轨段或重复文件。最好按采集批次或钢轨段隔离。若只能用原有同一个 validation 集，结果标为探索性，不另起一个 test 名称。

### 5. 80–100 分钟

清点两类真值，明确哪些图真实正常、哪些未标注。全黑掩膜可能代表空标注，只有标注规范确认后才能作 OK。对两条路线提供共同可评估 ID 清单，同时保留输入缺失与复核总数。

### 6. 100–120 分钟

输出 `audit.json`、`dev.csv`、`holdout.csv` 和 `exceptions.csv`。没有独立留出组时记录 `NO_INDEPENDENT_HOLDOUT`。此时后续真实分支只能做已披露的探索性复算。

## 代码阅读顺序

1. 先读本页的 I/O、验收边界和当前配置，再打开学生代码 `work/solution.py`，确认数据类型、坐标系/单位和错误状态约定。
2. 沿调用顺序阅读：清单字段定义 → `audit_manifest` → `check_groups` → 深度读取/配准审计 → `align_ids` → 输出分组与例外。
3. 对照 `lessons/d16/tests/` 中独立构造的夹具，先手算预期，再查看对应断言与失败分支。
4. 运行自己的实现后读 `runs/demo/d16/student/<run_id>/` 的逐步产物；最后才显式比较 `lessons/d16/reference/`，不复制参考答案。

## 预期观察

- 重复 ID、跨组、缺深度、UNKNOWN、缺真实正常样本各有诊断；没有独立留出明确 NO_INDEPENDENT_HOLDOUT。
- 指南验收原文：重复 ID、跨组泄漏、缺深度、未知标签、无正常样本五种情况都有明确输出。锁定调参组后再看参数表现。仅剩单一数据划分时不伪造独立结果。

## 常见错误

- 直接 zip 两个排序目录；相同分辨率误当配准证明；全黑 mask 未确认语义就标 OK；把曾看过开发图挪进独立留出；悄悄删掉未配对行。
- 指南特别提醒：如果第 11 周已经看过的图出现在留出清单中，将其视作已使用数据，重新梳理清单，并记录这次调整。

## 验收解释

五类异常有具体样本/行号和状态；留出集不存在就如实标记，不改名伪装 test；共同可评估、输入缺失、复核数可对账。

## 扩展思考

若多张相邻视频帧来自同一工件，提出按采集批次/轨段分组的替代划分，并说明只按图像随机切分会怎样偏乐观。

## 结果文件路径

- `runs/demo/d16/student/<run_id>/audit.json`
- `runs/demo/d16/student/<run_id>/dev.csv`
- `runs/demo/d16/student/<run_id>/holdout.csv`
- `runs/demo/d16/student/<run_id>/exceptions.csv`
- 本次运行归档：`runs/demo/d16/student/<run_id>/run.json`；最近一次学生结果：`runs/demo/d16/student/latest/`。
- 如果是教学、仿真或回放结果，应保留对应 DEMO/FIXTURE/TEACHING/REPLAY 标签；真实模型/设备未运行时写 NOT_RUN。

## 运行命令

```powershell
python lab.py start 16
python lab.py run 16
python lab.py check 16
python lab.py hint 16 1
python lab.py hint 16 2
python lab.py hint 16 3
python lab.py run 16 --ref
python lab.py check 16 --ref
```

## 口述题

为什么「模型从未训练过这张图」仍不足以证明它适合做最终独立评估？

## 不看答案重写的小任务

只改一个输入条件或参数，独立构造新夹具；先写预期，再运行并将输入、预期、实际、差异和对应结果文件路径记入 `work/d16/notes.md`。不要把参考实现直接复制到练习区。
