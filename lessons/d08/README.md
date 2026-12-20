# D08　用预留照片求外参，验证坐标方向

## 自己打开代码并编写

本课不是选择器式学习。先读完本页，再在 VSCode 文件树中打开学生代码：`work/d08/task.cpp`。按照本页“代码阅读顺序”自己补齐函数、保存并观察编译器提示。

C++ 课完成一轮修改后，在仓库根目录运行：

```powershell
./build.ps1 -Lesson 8 -LessonRun
```

输出路径和要观察的文件写在本页“结果文件路径”。每次修改一个小点，运行一次，再把预测、实际和差异记入 `work/d08/notes.md`。

完成自己的版本后，再打开参考源码 [`solution/solution.cpp`](solution/solution.cpp) 对照。参考源码用于复盘，不是开始学习时要先看的文件。

## 问题背景

在预留棋盘图上求板相对相机位姿，验证变换方向、逆变换和像素投影。

## 核心原理与公式

solvePnP 给出 p_cam=R·p_board+t；逆变换 p_board=Rᵀ(p_cam−t)，齐次逆矩阵平移为 −Rᵀt。

## 输入与输出

**输入**：预留图像角点、匹配其畸变状态的 K/D；角点索引拆成估姿点和 held-out 检查点。

**输出**：pose.yml、axes.png、held_points.csv；真实尺度有独立尺时另做平面长度验证。

## 六个学习阶段

### 1. 00–20 分钟

加载预留照片和 `camera.yml`。用原始畸变图上的像素点匹配 K、D。若先去畸变，改用对应的新内参和零畸变，避免校正两次。

### 2. 20–40 分钟

按固定索引把棋盘角点分为估姿点与检查点。让估姿点分布在各区域。调用 `solvePnP`，失败时停止本图投影并记录原因。

### 3. 40–60 分钟

用 `Rodrigues` 把旋转向量转成 R。写出 `p_cam = R · p_board + t`。把板原点代入核对平移方向，检查可见点在相机前方。

### 4. 60–80 分钟

反向变换为 `Rᵀ` 和 `−Rᵀt`。把三个板上点先变到相机再变回去，确认结果回到原点集。再故意只把平移取负，观察非零旋转下的错误。

### 5. 80–100 分钟

用 `projectPoints` 绘制坐标轴和检查点。算未参与该次位姿拟合的角点误差，另报参与拟合的点。两个误差含义不同。

### 6. 100–120 分钟

保存 `pose.yml`、`axes.png`、`held_points.csv`。有独立已知长度时，再用同平面标尺验证。若没有，只报告像素误差和变换自洽性。

## 代码阅读顺序

1. 先读本页的 I/O、验收边界和当前配置，再打开学生代码 `work/solution.cpp`，确认数据类型、坐标系/单位和错误状态约定。
2. 沿调用顺序阅读：camera.yml 与预留角点 → `estimatePose`/solvePnP → `invertPose` → `projectAxes`/projectPoints → held-out 误差。
3. 对照 `lessons/d08/tests/` 中独立构造的夹具，先手算预期，再查看对应断言与失败分支。
4. 运行自己的实现后读 `runs/demo/d08/student/<run_id>/` 的逐步产物；最后才显式比较 `lessons/d08/reference/`，不复制参考答案。

## 预期观察

- 给定 fx=fy=500,cx=320,cy=240，点(0.1,0.2,1)投影为(370,340)；先验变换往返恢复原点；相机前方点 Z>0。
- 指南验收原文：取 `fx=fy=500, cx=320, cy=240`，无畸变，相机点 (0.1,0.2,1) 投到 (370,340)。当只有一个像素、没有深度或平面约束时，能解释为何不能唯一恢复三维点。

## 常见错误

- 把 t 解释成相机在板坐标位置；畸变图像却用零畸变或去畸变图重复使用原始 K/D；仅取负 t 而不旋转；估姿点与检查点混用。
- 指南特别提醒：画出的轴完全反向时，先打印板原点的相机 Z 和第一行角点编号，再检查是否误用了逆变换。

## 验收解释

已知投影和非零旋转往返都正确；单像素没有深度/平面先验时只能约束一条射线，无法唯一求 3D 点。

## 扩展思考

固定相机、移动标定板与固定板、移动相机分别列出哪些外参应变；加入已知平面标尺，说明可额外检验什么。

## 结果文件路径

- `runs/demo/d08/student/<run_id>/pose.yml`
- `runs/demo/d08/student/<run_id>/axes.png`
- `runs/demo/d08/student/<run_id>/held_points.csv`
- 本次运行归档：`runs/demo/d08/student/<run_id>/run.json`；最近一次学生结果：`runs/demo/d08/student/latest/`。
- 如果是教学、仿真或回放结果，应保留对应 DEMO/FIXTURE/TEACHING/REPLAY 标签；真实模型/设备未运行时写 NOT_RUN。

## 运行命令

```powershell
python lab.py start 08
python lab.py run 08
python lab.py check 08
python lab.py hint 08 1
python lab.py hint 08 2
python lab.py hint 08 3
python lab.py run 08 --ref
python lab.py check 08 --ref
```

## 口述题

相机位置固定、标定板在移动时，哪些参数应变化，哪些应保持稳定？

## 不看答案重写的小任务

只改一个输入条件或参数，独立构造新夹具；先写预期，再运行并将输入、预期、实际、差异和对应结果文件路径记入 `work/d08/notes.md`。不要把参考实现直接复制到练习区。
