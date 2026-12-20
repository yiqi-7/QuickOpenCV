# D06　准备棋盘格，建立正确的点对应关系

## 自己打开代码并编写

本课不是选择器式学习。先读完本页，再在 VSCode 文件树中打开学生代码：`work/d06/task.py`。按照本页“代码阅读顺序”自己补齐函数、保存并观察编译器提示。

Python 课完成一轮修改后，在仓库根目录运行：

```powershell
py -3 work/d06/task.py
```

输出路径和要观察的文件写在本页“结果文件路径”。每次修改一个小点，运行一次，再把预测、实际和差异记入 `work/d06/notes.md`。

完成自己的版本后，再打开参考源码 [`solution/solution.py`](solution/solution.py) 对照。参考源码用于复盘，不是开始学习时要先看的文件。

## 问题背景

建立棋盘物点与图像角点的一一对应，为内参拟合准备分布充分、顺序一致的观测。

## 核心原理与公式

方格数为 10×7 时内角点为 (10−1)×(7−1)=9×6=54；物点 P_rc=(c·s,r·s,0)，单位随 square_size。

## 输入与输出

**输入**：board.json (cols,rows,square_size,unit,image_size)；相机图或合成棋盘图与精确投影点；拟合与预留视图。

**输出**：corners.csv、views.csv、corners_grid.png；图像检测角点与精确模拟点分开保存。

## 六个学习阶段

### 1. 00–15 分钟

从 10×7 方格棋盘开始，数出 9 列、6 行内角点。把第一个内角点设为板坐标原点，选定列方向为 X、行方向为 Y，板上 Z 为 0。

### 2. 15–35 分钟

有相机时固定分辨率、焦距和变焦，拍 15 至 20 张，覆盖中心、四角、不同距离和倾角。预留几张不参与求内参。没有相机时使用仓库的合成棋盘图与精确投影点两套材料。

### 3. 35–55 分钟

填写 `board.json` 的 `cols、rows、square_size、unit、image_size`。若格长 20 mm，第 2 行第 3 列内角点按从 1 起数是 (40,20,0) mm。格长未知就填 1，单位记为 `square`。

### 4. 55–80 分钟

灰度化，用 `findChessboardCorners` 从图像找内角点，成功后用 `cornerSubPix` 精化。画上编号 0、8、9、53，逐一检查顺序。导入外部棋盘样例时重新数内角点。

### 5. 80–100 分钟

列出失败、模糊、重复、分辨率不同的图。保留失败原因，去除大量几乎相同的视角。用图像中心位置的散点分布检查覆盖范围。

### 6. 100–120 分钟

导出 `corners.csv`、`views.csv` 和 `corners_grid.png`。模拟投影点与从图片检测出来的角点分开存放，后续分别用于数学验证与图像实验。

## 代码阅读顺序

1. 先读本页的 I/O、验收边界和当前配置，再打开学生代码 `work/solution.py`，确认数据类型、坐标系/单位和错误状态约定。
2. 沿调用顺序阅读：`board.json` → `board_points` → `detect_corners`（灰度、findChessboardCorners、cornerSubPix）→ `audit_views` → 编号图和 views.csv。
3. 对照 `lessons/d06/tests/` 中独立构造的夹具，先手算预期，再查看对应断言与失败分支。
4. 运行自己的实现后读 `runs/demo/d06/student/<run_id>/` 的逐步产物；最后才显式比较 `lessons/d06/reference/`，不复制参考答案。

## 预期观察

- 成功视图均为 54 点且顺序一致；20 mm 时最后一点为 (160,100,0) mm；中心散点覆盖图像各区而非集中同一小块。
- 指南验收原文：9×6 内角点共 54 个，最后一个为 (160,100,0) mm。每张成功图都有相同数量、同一顺序的图像点和物体点。

## 常见错误

- 把格子数误填成角点数；行列/宽高颠倒；角点编号顺序不一致；白边不足、模糊或棋盘不完整；重复近似视角降低约束。
- 指南特别提醒：找不到角点时先检查内角点数、棋盘白边、完整性和图像清晰度。不要通过交换图片宽高来掩盖行列错误。

## 验收解释

9×6=54，最后索引为列8/行5，物点 (8·20,5·20,0)=(160,100,0) mm；检测失败单独记录，不伪造角点补足。

## 扩展思考

比较 20 张近正视轻微平移图与多方向倾斜图的角点覆盖和后续参数稳定性；设计一条不依赖重投影误差单值的采集补拍规则。

## 结果文件路径

- `runs/demo/d06/student/<run_id>/corners.csv`
- `runs/demo/d06/student/<run_id>/views.csv`
- `runs/demo/d06/student/<run_id>/corners_grid.png`
- 本次运行归档：`runs/demo/d06/student/<run_id>/run.json`；最近一次学生结果：`runs/demo/d06/student/latest/`。
- 如果是教学、仿真或回放结果，应保留对应 DEMO/FIXTURE/TEACHING/REPLAY 标签；真实模型/设备未运行时写 NOT_RUN。

## 运行命令

```powershell
python lab.py start 06
python lab.py run 06
python lab.py check 06
python lab.py hint 06 1
python lab.py hint 06 2
python lab.py hint 06 3
python lab.py run 06 --ref
python lab.py check 06 --ref
```

## 口述题

为什么拍 20 张正对棋盘、仅有轻微平移的照片，仍可能无法稳定估计内参？

## 不看答案重写的小任务

只改一个输入条件或参数，独立构造新夹具；先写预期，再运行并将输入、预期、实际、差异和对应结果文件路径记入 `work/d06/notes.md`。不要把参考实现直接复制到练习区。
