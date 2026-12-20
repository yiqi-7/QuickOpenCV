# D23　选一个方向深入，三维测量或部署排错

## 自己打开代码并编写

本课不是选择器式学习。先读完本页，再在 VSCode 文件树中打开学生代码：`work/d23/task.py（部署支线为 work/d23/deploy.cpp）`。按照本页“代码阅读顺序”自己补齐函数、保存并观察编译器提示。

Python 课完成一轮修改后，在仓库根目录运行：

```powershell
py -3 work/d23/task.py
```

输出路径和要观察的文件写在本页“结果文件路径”。每次修改一个小点，运行一次，再把预测、实际和差异记入 `work/d23/notes.md`。

完成自己的版本后，再打开参考源码 [`solution/solution.py`](solution/solution.py) 对照。参考源码用于复盘，不是开始学习时要先看的文件。

## 问题背景

二选一完成扩展：A从RGB-D深度测局部表面残差；B把跨后端推理的第一处差异缩小到具体张量。默认 A，`--track deploy` 为 B。

## 核心原理与公式

A: Z=d/scale, X=(u−cx)Z/fx, Y=(v−cy)Z/fy；平面有符号距离=(aX+bY+cZ+d0)/sqrt(a²+b²+c²)。B:逐阶段同坐标比较，锁定 CPU/FP32/batch1，每次只修一个变量。

## 输入与输出

**输入**：A: 16位深度、scale/K、RGB配准、局部参考平面和+2mm凹陷；B: D19误差最大例及解码/缩放/归一化/输出张量。

**输出**：A residual.png、surface.json、可选 rail.ply、结构光学习笔记；B diagnosis.md、regression.csv。

## 六个学习阶段

### 1. 00–15 分钟

确认深度是否代表相机 Z、原始尺度、无效值、内参对应的分辨率、RGB 与深度配准关系。若是相对深度、视差或伪彩色，先查设备定义，缺信息就改用合成平面。

### 2. 15–35 分钟

手算 `Z=d/scale`、`X=(u−cx)Z/fx`、`Y=(v−cy)Z/fy`。取 `d=1000, scale=1000, fx=fy=500, cx=320, cy=240`。像素 (370,240) 得 (0.1,0,1) m。

### 3. 35–55 分钟

过滤无效深度，先对 3 个像素手算，再向量化整幅图。必要时按实际缩放和裁剪修正内参。若深度已注册到 RGB 网格，选用与该网格一致的内参。

### 4. 55–80 分钟

从缺陷周边完整的局部表面拟合参考平面，排除候选缺陷。先在水平合成平面做最小二乘或 SVD 验证，再考虑离群点和曲面影响。检查法向方向约定。

### 5. 80–100 分钟

按 `(aX+bY+cZ+d0)/sqrt(a²+b²+c²)` 求有符号点面距离。插入 2 mm 的合成凹陷，观察中心与周围差异。未知尺度保留相对值，不能报告物理深度。

### 6. 100–120 分钟

输出 `residual.png`、`surface.json` 和可选 `rail.ply`。补一段结构光学习笔记，说明已知投影图案、相机观测与几何标定如何帮助恢复深度，反光与遮挡会怎样干扰。

## 代码阅读顺序

1. 先读本页的 I/O、验收边界和当前配置，再打开学生代码 `work/solution.py`，确认数据类型、坐标系/单位和错误状态约定。
2. 沿调用顺序阅读：A `backproject` → `plane_residual` →残差图与surface记录；B读取D19 stages → `compareStages` →注入/修复错误 →回归表。
3. 对照 `lessons/d23/tests/` 中独立构造的夹具，先手算预期，再查看对应断言与失败分支。
4. 运行自己的实现后读 `runs/demo/d23/student/<run_id>/` 的逐步产物；最后才显式比较 `lessons/d23/reference/`，不复制参考答案。

## 预期观察

- A无噪水平面≈0，凹陷绝对残差≈2mm，法向翻转只反符号；B能定位通道/坐标/两端值的首个超容差阶段。
- 指南验收原文：合成无噪水平面残差接近 0，中心凹陷绝对残差接近 2 mm。无效像素不生成原点簇。能说明为什么一块全局平面未必适合弯曲轨面。

## 常见错误

- A假设16bit就是mm、忽略无效深度/配准/内参尺寸、参考平面包含凹陷、把弯曲轨面当全局平面；B一次修多个变量、只看叠加图、没锁输入和后端。
- 指南特别提醒：若点云比例差 1000 倍，先核对单位与 scale。若深度边缘紧贴错误物体，先查配准。

## 验收解释

按选择路线完成独立手算且写清物理单位或NOT_RUN；A凹陷可标符号且无原点簇；B人为错误触发并修复回归。两路线数字均非产线实测。

### 可选路线 B：部署排错 (`--track deploy`)

默认六阶段选择路线 A；如果选择部署岗路线 B，执行 `python lab.py run 23 --track deploy` 与 `python lab.py check 23 --track deploy`，按以下六步替代路线 A：

1. **00–15 分钟** 从 D19 选一张误差最大的图，固定 CPU、FP32、batch=1，记录推理环境。

2. **15–35 分钟** 逐层存解码后数组、缩放后数组、归一化张量、网络输出、最终概率图及阈值掩膜。

3. **35–55 分钟** 按顺序对齐形状、类型和数值。记录第一次超过容差的阶段、通道、坐标和两端数值。

4. **55–80 分钟** 只修一个变量，如 RGB/BGR 顺序、深度除数、插值方式或是否重复 sigmoid。使用同一输入重跑。

5. **80–100 分钟** 在颜色块、深度阶梯、真实或合成困难样本上做回归。若仍为不支持的算子，保留最小复现与回放路线。

6. **100–120 分钟** 输出 `diagnosis.md` 和 `regression.csv`，明确修复前后差异、尚未通过的分支以及本次能够证明的结论。

## 扩展思考

A讨论结构光图案、相机观测、反光遮挡；B选择真实需验证的颜色/深度/插值路径，写一条最小回归；未选分支写未做原因。

## 结果文件路径

- `runs/demo/d23/student/<run_id>/residual.png`
- `runs/demo/d23/student/<run_id>/surface.json`
- `runs/demo/d23/student/<run_id>/rail.ply (可选)`
- `runs/demo/d23/student/<run_id>/diagnosis.md (deploy)`
- `runs/demo/d23/student/<run_id>/regression.csv (deploy)`
- 本次运行归档：`runs/demo/d23/student/<run_id>/run.json`；最近一次学生结果：`runs/demo/d23/student/latest/`。
- 如果是教学、仿真或回放结果，应保留对应 DEMO/FIXTURE/TEACHING/REPLAY 标签；真实模型/设备未运行时写 NOT_RUN。

## 运行命令

```powershell
python lab.py start 23
python lab.py run 23
python lab.py check 23
python lab.py hint 23 1
python lab.py hint 23 2
python lab.py hint 23 3
python lab.py run 23 --ref
python lab.py check 23 --ref
```

## 口述题

16 位深度图为什么不天然等于毫米深度？

## 不看答案重写的小任务

只改一个输入条件或参数，独立构造新夹具；先写预期，再运行并将输入、预期、实际、差异和对应结果文件路径记入 `work/d23/notes.md`。不要把参考实现直接复制到练习区。
