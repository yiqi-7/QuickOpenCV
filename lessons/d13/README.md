# D13　比较 ORB 和 SIFT，学会读匹配连线

## 自己打开代码并编写

本课不是选择器式学习。先读完本页，再在 VSCode 文件树中打开学生代码：`work/d13/task.cpp`。按照本页“代码阅读顺序”自己补齐函数、保存并观察编译器提示。

C++ 课完成一轮修改后，在仓库根目录运行：

```powershell
./build.ps1 -Lesson 13 -LessonRun
```

输出路径和要观察的文件写在本页“结果文件路径”。每次修改一个小点，运行一次，再把预测、实际和差异记入 `work/d13/notes.md`。

完成自己的版本后，再打开参考源码 [`solution/solution.cpp`](solution/solution.cpp) 对照。参考源码用于复盘，不是开始学习时要先看的文件。

## 问题背景

比较二进制 ORB 与浮点 SIFT 描述子，从匹配质量而非匹配数量判断对应关系是否有区分度。

## 核心原理与公式

Lowe ratio: d1 < ρ·d2；默认 ORB WTA_K=2 用 Hamming，SIFT 浮点描述子用 L2。

## 输入与输出

**输入**：相同图像对，ORB/SIFT 关键点与描述子；ρ=0.65/0.75/0.85；空图与近邻不足夹具。

**输出**：matches.csv、matches_before.png、matches_after.png；含关键点数、描述子元信息、距离和 query/train 索引。

## 六个学习阶段

### 1. 00–20 分钟

在相同图像对上调用 `ORB::create`、`SIFT::create` 和 `detectAndCompute`。记录关键点数量、描述子行列、数据类型和特征提取时间。

### 2. 20–40 分钟

默认 ORB 用 `NORM_HAMMING`，默认浮点 SIFT 用 `NORM_L2`。使用 `BFMatcher` 做两近邻匹配。保持默认 ORB 的 `WTA_K=2`，不把二进制向量直接转浮点来凑类型。

### 3. 40–60 分钟

若某点的两个候选距离为 18 和 30，按 `d1 < 0.75 × d2` 判断。再试 24 和 30。先手算，随后用同样的数据测函数。

### 4. 60–80 分钟

处理描述子为空、有效近邻不足两个、次近邻距离为 0 等情况。拒绝没有区分度的配对。保存筛选前后连线，注意 `queryIdx` 与 `trainIdx` 的方向。

### 5. 80–100 分钟

按 0.65、0.75、0.85 扫描比值门槛。观察关键点是否集中在轨面一角、连线是否交叉、弱纹理图是否几乎无点。

### 6. 100–120 分钟

导出 `matches.csv`、`matches_before.png`、`matches_after.png`。对两种方法各留一例有效和一例不可靠的结果。找不到失败时加一张全灰图做边界测试。

## 代码阅读顺序

1. 先读本页的 I/O、验收边界和当前配置，再打开学生代码 `work/solution.cpp`，确认数据类型、坐标系/单位和错误状态约定。
2. 沿调用顺序阅读：`extractFeatures`/detectAndCompute → 描述子类型与 norm → `filterKnn`/2近邻 → 画筛前后连线 → 保存统计。
3. 对照 `lessons/d13/tests/` 中独立构造的夹具，先手算预期，再查看对应断言与失败分支。
4. 运行自己的实现后读 `runs/demo/d13/student/<run_id>/` 的逐步产物；最后才显式比较 `lessons/d13/reference/`，不复制参考答案。

## 预期观察

- 18/30 满足 d1<0.75d2；24/30不满足；空描述子为 NO_FEATURES；匹配数增多不保证几何正确。
- 指南验收原文：上述两组距离分别为保留和拒绝。空输入得到 `NO_FEATURES`，近邻不足不会发生数组越界。能用文件定位每条匹配对应的点。

## 常见错误

- 描述子与 norm 不匹配；近邻少于2访问越界；d2=0 无区分度；交换 queryIdx/trainIdx 会反转连线；不应把二进制向量转浮点伪造类型。
- 指南特别提醒：先看描述子类型再选距离度量。别把匹配得分和最终几何正确率写成同一个指标。

## 验收解释

手算 18<22.5 为保留、24<22.5 为拒绝；异常输入安全返回；图中连线能从 CSV 按索引复核。

## 扩展思考

对重复纹理轨面改变 ratio 门槛，另用空间分布或 RANSAC 内点率筛选；比较少量分散对应和大量集中对应的价值。

## 结果文件路径

- `runs/demo/d13/student/<run_id>/matches.csv`
- `runs/demo/d13/student/<run_id>/matches_before.png`
- `runs/demo/d13/student/<run_id>/matches_after.png`
- 本次运行归档：`runs/demo/d13/student/<run_id>/run.json`；最近一次学生结果：`runs/demo/d13/student/latest/`。
- 如果是教学、仿真或回放结果，应保留对应 DEMO/FIXTURE/TEACHING/REPLAY 标签；真实模型/设备未运行时写 NOT_RUN。

## 运行命令

```powershell
python lab.py start 13
python lab.py run 13
python lab.py check 13
python lab.py hint 13 1
python lab.py hint 13 2
python lab.py hint 13 3
python lab.py run 13 --ref
python lab.py check 13 --ref
```

## 口述题

为什么弱纹理轨面上，两条边界有时比大量局部特征更有用？

## 不看答案重写的小任务

只改一个输入条件或参数，独立构造新夹具；先写预期，再运行并将输入、预期、实际、差异和对应结果文件路径记入 `work/d13/notes.md`。不要把参考实现直接复制到练习区。
