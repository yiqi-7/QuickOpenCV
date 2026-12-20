# D10　求手眼矩阵，再故意破坏配对

## 自己打开代码并编写

本课不是选择器式学习。先读完本页，再在 VSCode 文件树中打开学生代码：`work/d10/task.cpp`。按照本页“代码阅读顺序”自己补齐函数、保存并观察编译器提示。

C++ 课完成一轮修改后，在仓库根目录运行：

```powershell
./build.ps1 -Lesson 10 -LessonRun
```

输出路径和要观察的文件写在本页“结果文件路径”。每次修改一个小点，运行一次，再把预测、实际和差异记入 `work/d10/notes.md`。

完成自己的版本后，再打开参考源码 [`solution/solution.cpp`](solution/solution.cpp) 对照。参考源码用于复盘，不是开始学习时要先看的文件。

## 问题背景

对正确同步的机器人 G 与相机 C 求固定相机到末端 X，并用留出闭合关系和错配实验揭示求解器不会自动识别时间错误。

## 核心原理与公式

G_i·X·C_i=B；OpenCV 输入方向为 gripper2base 与 target2cam，返回 cam2gripper=X。旋转差 θ=acos(clamp((tr(R_estR_trueᵀ)−1)/2,−1,1))。

## 输入与输出

**输入**：D09 pairs_fit 14 组和独立 pairs_verify 4 组；G/C 按 ID join；注入循环错移、单轴退化或噪声对照。

**输出**：handeye.yml、pose_errors.csv；方法名、拟合/验证分开，真机无 B 真值时报告固定板离散程度。

## 六个学习阶段

### 1. 00–20 分钟

用 ID 连接 G 和 C，检查重复项、缺项、单位和旋转合法性。只把 14 组拟合数据送入求解函数。输入分别对应 `gripper2base` 和 `target2cam`。

### 2. 20–40 分钟

用 `cv::calibrateHandEye` 求解，选择一种方法并在日志中写明，例如 `CALIB_HAND_EYE_PARK`。输出 `cam2gripper` 就是 X。不要将求解结果默认再取逆。

### 3. 40–60 分钟

对比 `X_est` 与 `X_true`。平移误差取两平移向量差的二范数。旋转误差令 `R_delta = R_est · R_trueᵀ`，求 `acos(clamp((trace(R_delta)−1)/2,−1,1))` 并换算成度。

### 4. 60–80 分钟

用四组正确的验证对算 `B_i = G_i · X_est · C_i`，逐一和真实 B 比较。真机若没有 B 真值，可比较固定板位姿离散程度，并另做独立测量。

### 5. 80–100 分钟

仅在拟合组内把 C 循环错移一个索引，重新求解。另做单轴退化或加噪声实验。保存失败、非有限输出或误差变大的具体表现，别把失败写成零误差。

### 6. 100–120 分钟

输出 `handeye.yml` 和 `pose_errors.csv`。任选 i、j，从两条闭合式推出 `inverse(G_j) · G_i · X = X · C_j · inverse(C_i)`，说明它怎样对应常见的 `AX=XB`。此处方程右边的相对运动与前文固定板位姿 B 用途不同。

## 代码阅读顺序

1. 先读本页的 I/O、验收边界和当前配置，再打开学生代码 `work/solution.cpp`，确认数据类型、坐标系/单位和错误状态约定。
2. 沿调用顺序阅读：按 ID 校验 → `solveEyeInHand`/calibrateHandEye → `poseError` → 验证 B_i=G_iX_estC_i → 再看错配与退化。
3. 对照 `lessons/d10/tests/` 中独立构造的夹具，先手算预期，再查看对应断言与失败分支。
4. 运行自己的实现后读 `runs/demo/d10/student/<run_id>/` 的逐步产物；最后才显式比较 `lessons/d10/reference/`，不复制参考答案。

## 预期观察

- 无噪模拟应接近 X 真值；错配可输出看似有效但误差大/闭合离散；NaN/失败不能记零误差。
- 指南验收原文：能对照无噪声、噪声、错配三组结果。无噪声模拟以旋转误差低于 0.01°、平移误差低于 0.01 mm 为教学检查值。只有无噪声合成数据使用此门槛。

## 常见错误

- 误解 OpenCV 输入方向或返回后再次求逆；旋转 acos 未 clamp；姿态单位不一致；混用拟合和验证；错配时仍沿用验证真值次序。
- 指南特别提醒：误差接近千倍先查单位。角度出现 NaN 先查矩阵合法性和反余弦输入范围。验证时不要再打乱验证对。

## 验收解释

无噪合成检查值：旋转误差<0.01°、平移误差<0.01 mm；仅限本夹具，不应用于真机。能从闭合式推出相对运动 AX=XB。

## 扩展思考

设计真实采集的同步检查步骤与非平行运动要求；分析错一帧为什么仍能产生数值解，需用什么外部证据识别。

## 结果文件路径

- `runs/demo/d10/student/<run_id>/handeye.yml`
- `runs/demo/d10/student/<run_id>/pose_errors.csv`
- 本次运行归档：`runs/demo/d10/student/<run_id>/run.json`；最近一次学生结果：`runs/demo/d10/student/latest/`。
- 如果是教学、仿真或回放结果，应保留对应 DEMO/FIXTURE/TEACHING/REPLAY 标签；真实模型/设备未运行时写 NOT_RUN。

## 运行命令

```powershell
python lab.py start 10
python lab.py run 10
python lab.py check 10
python lab.py hint 10 1
python lab.py hint 10 2
python lab.py hint 10 3
python lab.py run 10 --ref
python lab.py check 10 --ref
```

## 口述题

用 90 秒说清「眼在手上、四个坐标系、如何配对、求什么、怎么验、还差哪一步实机验证」。

## 不看答案重写的小任务

只改一个输入条件或参数，独立构造新夹具；先写预期，再运行并将输入、预期、实际、差异和对应结果文件路径记入 `work/d10/notes.md`。不要把参考实现直接复制到练习区。
