# D15　确定定位方案，准备分割模型输出

## 自己打开代码并编写

本课不是选择器式学习。先读完本页，再在 VSCode 文件树中打开学生代码：`work/d15/task.cpp`。按照本页“代码阅读顺序”自己补齐函数、保存并观察编译器提示。

C++ 课完成一轮修改后，在仓库根目录运行：

```powershell
./build.ps1 -Lesson 15 -LessonRun
```

输出路径和要观察的文件写在本页“结果文件路径”。每次修改一个小点，运行一次，再把预测、实际和差异记入 `work/d15/notes.md`。

完成自己的版本后，再打开参考源码 [`solution/solution.cpp`](solution/solution.cpp) 对照。参考源码用于复盘，不是开始学习时要先看的文件。

## 问题背景

按照扰动类型选择定位器，并把 ROI 定位结果接入检测和浮点分数图路径。

## 核心原理与公式

失败样本始终留在总分母中；ROI 失败必须 REVIEW；原图→模型→原图坐标映射应可追踪，分数保持浮点。

## 输入与输出

**输入**：D12/D13/D14五种定位器的同一案例结果；传统流水线；独立 DEMO_SCORE 或实际 Python 模型分数及 model_io 元数据。

**输出**：roi_comparison.csv、roi_policy.json、scores/<id>.f32、model_io.json；真实不可用时标 DEMO_SCORE。

## 六个学习阶段

### 1. 00–20 分钟

合并固定、边界、模板、ORB 和 SIFT 的结果。按扰动类型分别列总数、成功数、失败数、成功样本 IoU 中位数和耗时。失败不从总样本中消失。

### 2. 20–40 分钟

提前写选型规则，例如优先看复核数量，再比较有效定位精度和时间。用同一套规则选方法。保留简单固定 ROI 作为对照，写一句什么时候需要重选。

### 3. 40–60 分钟

把选中的定位器接到 D05。先验证参考图，再验证平移图。定位失败必须输出 `REVIEW`，不能继续拿空掩膜做 OK 判断。

### 4. 60–80 分钟

让检测结果回到整图坐标。若只裁了 ROI，就加偏移。若先做了配准，保存变换方向并逆映射。二值掩膜用最近邻。检查框和真实边缘是否对齐。

### 5. 80–105 分钟

运行 `python lab.py run 15`。模拟路线生成独立于标签的教学分数图。真实路线用已有权重、验证预处理与主输出，在 Python 端保存一张浮点结果、输入形状、归一化、缩放和通道顺序。

### 6. 105–120 分钟

导出 `roi_comparison.csv`、`roi_policy.json`、`scores/` 和 `model_io.json`。检查分数图是 logits 还是概率、是否已经恢复原尺寸。模型尚不可用时清楚写明 `DEMO_SCORE`。

## 代码阅读顺序

1. 先读本页的 I/O、验收边界和当前配置，再打开学生代码 `work/solution.cpp`，确认数据类型、坐标系/单位和错误状态约定。
2. 沿调用顺序阅读：定位汇总与规则 → `chooseRoi` → ROI 坐标回映 → `inspectWithRoi` → 分数来源/预处理元数据 → outputs。
3. 对照 `lessons/d15/tests/` 中独立构造的夹具，先手算预期，再查看对应断言与失败分支。
4. 运行自己的实现后读 `runs/demo/d15/student/<run_id>/` 的逐步产物；最后才显式比较 `lessons/d15/reference/`，不复制参考答案。

## 预期观察

- 按一个预设规则选型并保留固定 ROI 对照；失败纳入统计；一个像素从原图映到模型输入再回到整图同位。
- 指南验收原文：能用两个具体案例解释选型。拿一个像素从原图追到模型输入再回到整图，坐标方向一致。模型分数保留浮点值，不用展示用的 8 位热力图代替。

## 常见错误

- 仅成功定位样本算均值；模型已有全图路径却擅自裁剪输入；展示热力图 8-bit 代替浮点分数；没区分 logits/probability、尺寸恢复与通道序。
- 指南特别提醒：DCPNet 训练时若接收整幅图，先保持正式推理路径，在回到整图后对结果应用相同有效区域。不要默默改成裁剪输入。

## 验收解释

能够解释两个具体案例为何选该定位器；无效 ROI→REVIEW；模拟与实际分数来源显式区分；坐标变换链闭合。

## 扩展思考

当 IoU 高但失败样本多、或复核率下降但时延增高时如何按安全约束决策？写出触发重选方法的可观测条件。

## 结果文件路径

- `runs/demo/d15/student/<run_id>/roi_comparison.csv`
- `runs/demo/d15/student/<run_id>/roi_policy.json`
- `runs/demo/d15/student/<run_id>/scores/`
- `runs/demo/d15/student/<run_id>/model_io.json`
- 本次运行归档：`runs/demo/d15/student/<run_id>/run.json`；最近一次学生结果：`runs/demo/d15/student/latest/`。
- 如果是教学、仿真或回放结果，应保留对应 DEMO/FIXTURE/TEACHING/REPLAY 标签；真实模型/设备未运行时写 NOT_RUN。

## 运行命令

```powershell
python lab.py start 15
python lab.py run 15
python lab.py check 15
python lab.py hint 15 1
python lab.py hint 15 2
python lab.py hint 15 3
python lab.py run 15 --ref
python lab.py check 15 --ref
```

## 口述题

处理时间短、有效样本平均 IoU 高，但部分样本无输出，这个方法值得采用吗？说清评价分母。

## 不看答案重写的小任务

只改一个输入条件或参数，独立构造新夹具；先写预期，再运行并将输入、预期、实际、差异和对应结果文件路径记入 `work/d15/notes.md`。不要把参考实现直接复制到练习区。
