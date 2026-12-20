# D07　估计内参、畸变和逐图误差

## 自己打开代码并编写

本课不是选择器式学习。先读完本页，再在 VSCode 文件树中打开学生代码：`work/d07/task.cpp`。按照本页“代码阅读顺序”自己补齐函数、保存并观察编译器提示。

C++ 课完成一轮修改后，在仓库根目录运行：

```powershell
./build.ps1 -Lesson 7 -LessonRun
```

输出路径和要观察的文件写在本页“结果文件路径”。每次修改一个小点，运行一次，再把预测、实际和差异记入 `work/d07/notes.md`。

完成自己的版本后，再打开参考源码 [`solution/solution.cpp`](solution/solution.cpp) 对照。参考源码用于复盘，不是开始学习时要先看的文件。

## 问题背景

用多视角标定估计相机 K 与畸变，并区分逐图误差和全体角点误差。

## 核心原理与公式

K=[[fx,0,cx],[0,fy,cy],[0,0,1]]；无畸变 u=fxX/Z+cx, v=fyY/Z+cy。逐图 RMS=sqrt(Σ(||p−p̂||²)/N)。

## 输入与输出

**输入**：D06 拟合视图中的同序物点/像点、真实 imageSize=(width,height)；不是棋盘 9×6；留出图用于查看。

**输出**：camera.yml 含 K、D、分辨率、棋盘单位、视图 ID、选项；每图 RMS 和 undistort 对照。

## 六个学习阶段

### 1. 00–15 分钟

写出内参矩阵 `K = [[fx,0,cx],[0,fy,cy],[0,0,1]]`。用无畸变公式 `u=fx·X/Z+cx`、`v=fy·Y/Z+cy` 手算一个点。

### 2. 15–35 分钟

只加载 D06 用于拟合的视图，逐张检查点数及图像大小。传给标定函数的 `imageSize` 是图像宽高，棋盘规格 9×6 不填在这里。

### 3. 35–55 分钟

调用 `calibrateCamera`，打印 `K`、畸变参数 `D`、每张图的旋转向量和平移向量。先用默认针孔模型，写下实际返回的畸变系数个数。

### 4. 55–75 分钟

对每个视图调用 `projectPoints`。按 `sqrt(sum((u-u_hat)^2 + (v-v_hat)^2) / N)` 计算该图每个角点的 RMS 误差，单位 px。总体 RMS 用全部点的平方误差汇总后再开方。

### 5. 75–100 分钟

按误差排序，查看最差的两张图。用 `undistort` 导出前后对照，观察边缘直线和裁切。多做一次错误焦距的对照，看残差如何分布。

### 6. 100–120 分钟

用 `cv::FileStorage` 保存 `camera.yml`，含 K、D、原图分辨率、标定板单位、视图 ID 和标定选项。重新读入并投影一次，确认与保存前相符。

## 代码阅读顺序

1. 先读本页的 I/O、验收边界和当前配置，再打开学生代码 `work/solution.cpp`，确认数据类型、坐标系/单位和错误状态约定。
2. 沿调用顺序阅读：加载拟合 ID → `fitCamera`/calibrateCamera → `viewRmse`/projectPoints → `saveCalibration`/FileStorage → 回读并再投影。
3. 对照 `lessons/d07/tests/` 中独立构造的夹具，先手算预期，再查看对应断言与失败分支。
4. 运行自己的实现后读 `runs/demo/d07/student/<run_id>/` 的逐步产物；最后才显式比较 `lessons/d07/reference/`，不复制参考答案。

## 预期观察

- 逐图误差可差异很大而整体 RMS 由全部角点平方误差汇总；棋盘边缘直线校正可能伴随边缘裁切。
- 指南验收原文：两个点的误差向量为 (3,4) 和 (0,0) px 时，逐点 RMS 为 `sqrt(25/2) ≈ 3.536 px`。模拟数据另对比已知内参，真机数据保存实测误差，不套用统一达标线。

## 常见错误

- imageSize 宽高写反或误用棋盘规格；混合缩放/裁剪后的图像；视角单一；重复把畸变校正两次；只报总体数而隐藏最差图。
- 指南特别提醒：若得到异常大的焦距，检查视角是否单一、坐标顺序是否反了、实际图像是否发生过裁剪或缩放。

## 验收解释

误差向量(3,4)和(0,0)的逐点 RMS=sqrt((25+0)/2)=3.536 px；可读回 camera.yml。该像素误差不能换算成 mm 定位精度。

## 扩展思考

移除逐图误差最大的照片重新拟合，比较 K、D 与整体误差；解释何时删除异常图会掩盖真实系统问题。

## 结果文件路径

- `runs/demo/d07/student/<run_id>/camera.yml`
- `runs/demo/d07/student/<run_id>/per_view_errors.csv`
- `runs/demo/d07/student/<run_id>/undistort_grid.png`
- 本次运行归档：`runs/demo/d07/student/<run_id>/run.json`；最近一次学生结果：`runs/demo/d07/student/latest/`。
- 如果是教学、仿真或回放结果，应保留对应 DEMO/FIXTURE/TEACHING/REPLAY 标签；真实模型/设备未运行时写 NOT_RUN。

## 运行命令

```powershell
python lab.py start 07
python lab.py run 07
python lab.py check 07
python lab.py hint 07 1
python lab.py hint 07 2
python lab.py hint 07 3
python lab.py run 07 --ref
python lab.py check 07 --ref
```

## 口述题

为什么重投影误差 0.3 px 不能直接写成机械臂定位误差 0.3 mm？

## 不看答案重写的小任务

只改一个输入条件或参数，独立构造新夹具；先写预期，再运行并将输入、预期、实际、差异和对应结果文件路径记入 `work/d07/notes.md`。不要把参考实现直接复制到练习区。
