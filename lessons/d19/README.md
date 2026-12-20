# D19　验证 Python 与 C++ 是否算出同一个结果

## 自己打开代码并编写

本课不是选择器式学习。先读完本页，再在 VSCode 文件树中打开学生代码：`work/d19/task.cpp`。按照本页“代码阅读顺序”自己补齐函数、保存并观察编译器提示。

C++ 课完成一轮修改后，在仓库根目录运行：

```powershell
./build.ps1 -Lesson 19 -LessonRun
```

输出路径和要观察的文件写在本页“结果文件路径”。每次修改一个小点，运行一次，再把预测、实际和差异记入 `work/d19/notes.md`。

完成自己的版本后，再打开参考源码 [`solution/solution.cpp`](solution/solution.cpp) 对照。参考源码用于复盘，不是开始学习时要先看的文件。

## 问题背景

逐阶段核验 Python/C++ 的张量、模型输出与后处理是否一致；环境不足时仍完成浮点回放路径。

## 核心原理与公式

float32连续数组字节数=4×维度乘积；数值对比看 max/mean absolute diff 与 atol+rtol，格式检查通过不等于语义一致。

## 输入与输出

**输入**：彩色块 BGR/RGB 探针；16-bit深度{0,1,255,256,1000}；Python保存 tensor/output；A实际模型、B教学 ONNX、C f32回放三选一。

**输出**：parity.json、first_diff.csv、backend.txt，逐阶段记录名称、形状、dtype、布局、误差及 NOT_RUN。

## 六个学习阶段

### 1. 00–15 分钟

选路线，固定一对输入和一个主输出。将模型置于验证模式，关闭梯度。在 Python 端记录输入名、输出名、dtype、形状、通道顺序、均值方差、深度缩放、是否已做激活。

### 2. 15–35 分钟

用一张三通道颜色块和一张含 `0、1、255、256、1000` 的 16 位深度图做输入探针。分别检查 BGR 到 RGB、HWC 到 CHW、深度无效值处理。真实分支必须与原研究代码一致，原始单通道深度是否扩通道由实际实现决定。

### 3. 35–55 分钟

路线 A 优先固定批量 1 和已有输入尺寸，按本机 PyTorch 导出接口执行 `torch.onnx.export`。用 `onnx.checker.check_model` 检查图，再用 Python ONNX Runtime 与原模型对比。路线 B 用教学图，路线 C 将输入输出按约定保存为原始浮点数组和元数据。

### 4. 55–80 分钟

先让 C++ 直接读 Python 保存的输入张量，暂时绕开 C++ 预处理。A/B 检查图的实际输入名、数量和尺寸后创建会话并调用 `Run`。C 检查文件长度、字节序和形状，再做反序列化。

### 5. 80–100 分钟

换成 C++ 自己读图和预处理。逐层比较输入、原始输出、概率图、最终掩膜和 OK/NG。输出最大绝对差、平均绝对差、最差位置和不一致像素数量。不要只检查最后的判定。

### 6. 100–120 分钟

保存 `parity.json`、`first_diff.csv` 和 `backend.txt`。若导出卡在算子，记录版本、算子、形状和最小可复现步骤，切到 C 做完后处理，D23 再处理阻塞。

## 代码阅读顺序

1. 先读本页的 I/O、验收边界和当前配置，再打开学生代码 `work/solution.cpp`，确认数据类型、坐标系/单位和错误状态约定。
2. 沿调用顺序阅读：Python model_io → 预处理 → `loadTensor` → 可选 `runOrt` → `compareTensor` 输入/原输出/概率/掩膜/决定 → 最差位置。
3. 对照 `lessons/d19/tests/` 中独立构造的夹具，先手算预期，再查看对应断言与失败分支。
4. 运行自己的实现后读 `runs/demo/d19/student/<run_id>/` 的逐步产物；最后才显式比较 `lessons/d19/reference/`，不复制参考答案。

## 预期观察

- 同一份 float32 字节回放精确一致；跨后端以预先记录容差排查；只看相似叠加图不能证明张量一致。
- 指南验收原文：回放同一份 float32 字节应精确相等。模型跨后端比较用预先记录的容差，例如先以 CPU FP32 的 `atol=1e-5, rtol=1e-4` 作排查起点，另查阈值附近是否翻转。未跑真实模型要写 `NOT_RUN`。

## 常见错误

- HWC/CHW混淆；BGR/RGB颠倒；深度单位或无效值不一致；重复激活；C连续行优先字节数或端序错误；真实模型未运行却写通过。
- 指南特别提醒：相同输入下模型一致、自行读图后不一致，优先查预处理。输入相同但网络输出不同，查导出图、算子和主输出选择。原始输出一致但掩膜不同，查激活、插值和阈值。

## 验收解释

故意布局错误被检测，首差阶段与坐标明确；回放精确相等；真实 DCPNet 未运行写 NOT_RUN，教学模型标TEACHING。

## 扩展思考

当原始输出只存在微小误差但阈值附近掩膜翻转，找到阈值裕量最小的像素并设计容差和回归案例。

## 结果文件路径

- `runs/demo/d19/student/<run_id>/parity.json`
- `runs/demo/d19/student/<run_id>/first_diff.csv`
- `runs/demo/d19/student/<run_id>/backend.txt`
- 本次运行归档：`runs/demo/d19/student/<run_id>/run.json`；最近一次学生结果：`runs/demo/d19/student/latest/`。
- 如果是教学、仿真或回放结果，应保留对应 DEMO/FIXTURE/TEACHING/REPLAY 标签；真实模型/设备未运行时写 NOT_RUN。

## 运行命令

```powershell
python lab.py start 19
python lab.py run 19
python lab.py check 19
python lab.py hint 19 1
python lab.py hint 19 2
python lab.py hint 19 3
python lab.py run 19 --ref
python lab.py check 19 --ref
```

## 口述题

一次 ONNX 格式检查通过，为什么仍然需要数值对齐实验？

## 不看答案重写的小任务

只改一个输入条件或参数，独立构造新夹具；先写预期，再运行并将输入、预期、实际、差异和对应结果文件路径记入 `work/d19/notes.md`。不要把参考实现直接复制到练习区。
