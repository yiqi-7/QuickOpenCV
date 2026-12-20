# D09　自己造一套有真值的眼在手上数据

## 自己打开代码并编写

本课不是选择器式学习。先读完本页，再在 VSCode 文件树中打开学生代码：`work/d09/task.py`。按照本页“代码阅读顺序”自己补齐函数、保存并观察编译器提示。

Python 课完成一轮修改后，在仓库根目录运行：

```powershell
py -3 work/d09/task.py
```

输出路径和要观察的文件写在本页“结果文件路径”。每次修改一个小点，运行一次，再把预测、实际和差异记入 `work/d09/notes.md`。

完成自己的版本后，再打开参考源码 [`solution/solution.py`](solution/solution.py) 对照。参考源码用于复盘，不是开始学习时要先看的文件。

## 问题背景

用已知 X、B 与机器人位姿 G 合成眼在手上观测 C，让求解前先验证坐标方向与代数闭合。

## 核心原理与公式

T_A_B 把 B 系列向量映到 A；G_i·X·C_i=B，故 C_i=inverse(G_i·X)·B。

## 输入与输出

**输入**：X: Rz(12°)Ry(−8°)Rx(5°), t=(35,−15,60) mm；B=(I,(0,0,900)mm)；种子314产生18个 G。

**输出**：pairs_fit.csv (14组)、pairs_verify.csv (4组)、truth.json；另存加小位姿噪声版本。

## 六个学习阶段

### 1. 00–15 分钟

从一个板上点出发，依次应用 C、X、G。写下 `G_i · X · C_i = B` 和 `C_i = inverse(G_i · X) · B`。代码中矩阵相乘用 `@`，不用数组逐元素乘法。

### 2. 15–35 分钟

实现构造和求逆。旋转先用度数便于阅读，送入三角函数前转弧度。平移统一为 mm。检查 `RᵀR≈I`、`det(R)≈1` 和齐次矩阵末行。

### 3. 35–55 分钟

设置 X 的旋转为 `Rz(12°) · Ry(−8°) · Rx(5°)`，平移为 (35,−15,60) mm。设置 B 旋转为单位阵，平移为 (0,0,900) mm。先手算 G 和 X 都是单位阵的特例。

### 4. 55–80 分钟

用种子 314 生成 18 组 G。绕三个轴分别从 −25° 到 25° 取角度，平移从 X、Y 各 ±100 mm、Z 为 200 至 350 mm 的范围取值。检查存在非平行的相对旋转轴。每一组按公式算 C。

### 5. 80–100 分钟

前 14 组用于求解，后 4 组只做验证。用双精度检查每个 `G_i · X · C_i`。结果不一致时先排查乘法顺序、度与弧度、mm 与 m。

### 6. 100–120 分钟

保存 `pairs_fit.csv`、`pairs_verify.csv` 和独立的 `truth.json`。每组按 ID 写 4×4 矩阵，统一行优先展开。真值只给验证器。再生成一份加入小量位姿噪声的数据用于观察。

## 代码阅读顺序

1. 先读本页的 I/O、验收边界和当前配置，再打开学生代码 `work/solution.py`，确认数据类型、坐标系/单位和错误状态约定。
2. 沿调用顺序阅读：坐标约定/矩阵列 → `make_transform` → `inverse_se3` → `simulate_pairs` → GXC 闭合检查 → 拟合/验证 ID 划分。
3. 对照 `lessons/d09/tests/` 中独立构造的夹具，先手算预期，再查看对应断言与失败分支。
4. 运行自己的实现后读 `runs/demo/d09/student/<run_id>/` 的逐步产物；最后才显式比较 `lessons/d09/reference/`，不复制参考答案。

## 预期观察

- 旋转矩阵 RᵀR≈I、det(R)≈1、齐次末行正确；18组 GXC≈B；拟合和验证 ID 不交叉。
- 指南验收原文：18 组中拟合与验证 ID 无交集。无噪声时，双精度下 18 次闭合关系都满足预设数值容差。本练习验证刚体代数，未模拟所有视场、遮挡或机械约束。

## 常见错误

- 数组逐元素 `*` 代替矩阵乘法；乘法次序错；度未转弧度；mm/m 混用；相对旋转轴近乎平行导致信息不足；truth 误传给求解器。
- 指南特别提醒：逆矩阵顺序是 `inverse(X) · inverse(G)`。若坐标系无法首尾相接，先修正方向再调数值。

## 验收解释

无噪声双精度下 18 组闭合关系均在预先设定容差内；这是刚体代数验证，不代表相机视场/遮挡/真实标定性能。

## 扩展思考

更换随机种子和真实 X 真值重跑，检查是否硬编码；逐步增加旋转噪声并画闭合误差分布。

## 结果文件路径

- `runs/demo/d09/student/<run_id>/pairs_fit.csv`
- `runs/demo/d09/student/<run_id>/pairs_verify.csv`
- `runs/demo/d09/student/<run_id>/truth.json`
- 本次运行归档：`runs/demo/d09/student/<run_id>/run.json`；最近一次学生结果：`runs/demo/d09/student/latest/`。
- 如果是教学、仿真或回放结果，应保留对应 DEMO/FIXTURE/TEACHING/REPLAY 标签；真实模型/设备未运行时写 NOT_RUN。

## 运行命令

```powershell
python lab.py start 09
python lab.py run 09
python lab.py check 09
python lab.py hint 09 1
python lab.py hint 09 2
python lab.py hint 09 3
python lab.py run 09 --ref
python lab.py check 09 --ref
```

## 口述题

为什么仅沿一个方向平移很多次仍不足以稳妥求解手眼旋转？

## 不看答案重写的小任务

只改一个输入条件或参数，独立构造新夹具；先写预期，再运行并将输入、预期、实际、差异和对应结果文件路径记入 `work/d09/notes.md`。不要把参考实现直接复制到练习区。
