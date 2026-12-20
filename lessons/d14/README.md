# D14　用 RANSAC 验证配准，拒绝不可信位置

## 自己打开代码并编写

本课不是选择器式学习。先读完本页，再在 VSCode 文件树中打开学生代码：`work/d14/task.cpp`。按照本页“代码阅读顺序”自己补齐函数、保存并观察编译器提示。

C++ 课完成一轮修改后，在仓库根目录运行：

```powershell
./build.ps1 -Lesson 14 -LessonRun
```

输出路径和要观察的文件写在本页“结果文件路径”。每次修改一个小点，运行一次，再把预测、实际和差异记入 `work/d14/notes.md`。

完成自己的版本后，再打开参考源码 [`solution/solution.cpp`](solution/solution.cpp) 对照。参考源码用于复盘，不是开始学习时要先看的文件。

## 问题背景

在匹配点存在离群的情况下估计平面单应，并依据内点空间覆盖及 ROI 几何合法性拒绝不可信结果。

## 核心原理与公式

同一平面的齐次像点满足 λ[x′,y′,1]ᵀ=H[x,y,1]ᵀ；最少4个非退化对应点，RANSAC 阈值按像素误差解释。

## 输入与输出

**输入**：8对点（6真平移、2离群）；3点不足和全共线反例；ROI四角；D11真值仅离线评分。

**输出**：inliers.png、projected_roi.png、geometry.csv（内点数/比例/分布、四角、IoU和误差）。

## 六个学习阶段

### 1. 00–15 分钟

画出参考点到目标点的映射方向。只在同一近似平面内讨论单应性，明显三维起伏与视差要单独标为适用性风险。

### 2. 15–35 分钟

准备 8 对人工点，其中 6 对符合已知平移、2 对为明显离群点。另准备 3 对点和全共线点的负例。先用这些小数据排查坐标与索引。

### 3. 35–55 分钟

少于 4 对或几何退化时提前拒绝。用 `findHomography(src,dst,RANSAC,3.0,mask)` 估计 H，3.0 是本练习的像素阈值。检查 H 是否为空、非有限或异常。

### 4. 55–75 分钟

统计内点数量、比例和分布。把参考 ROI 的四个角用 `perspectiveTransform` 映射到目标图。检查自交、面积变化、越界和内点集中问题。

### 5. 75–100 分钟

区分运行时可以使用的检查与离线真值评分。运行时只看匹配质量和几何合法性。离线再用 D11 真值算 IoU、四角平均像素误差及失败率。

### 6. 100–120 分钟

保存 `inliers.png`、`projected_roi.png`、`geometry.csv`。在同一对图上换 1、3、5 px 门槛，检查哪些误匹配进入内点集合。

## 代码阅读顺序

1. 先读本页的 I/O、验收边界和当前配置，再打开学生代码 `work/solution.cpp`，确认数据类型、坐标系/单位和错误状态约定。
2. 沿调用顺序阅读：src→dst方向图 → `estimateHomography`/findHomography RANSAC → H合法与内点 → `validateRoi`/perspectiveTransform → 离线真值评分。
3. 对照 `lessons/d14/tests/` 中独立构造的夹具，先手算预期，再查看对应断言与失败分支。
4. 运行自己的实现后读 `runs/demo/d14/student/<run_id>/` 的逐步产物；最后才显式比较 `lessons/d14/reference/`，不复制参考答案。

## 预期观察

- 已知平移方向恢复；少于4点、共线或空/非有限 H 为 REVIEW；很多内点集中一角仍有风险。
- 指南验收原文：已知平移的无噪声点能还原正确方向。少于四对点、全共线或空 H 都走复核。高内点数且覆盖区域很小的例子要标出风险。

## 常见错误

- src/dst颠倒；共线点数够但几何退化；只报内点总数不看分布；把离线真值参与在线筛选；把空 ROI 当无缺陷。
- 指南特别提醒：H 看起来合理但 ROI 跑出图外时，先用一个已知点测试正向映射，再看是否把源图与目标图颠倒。

## 验收解释

点方向、ROI 四角在目标图坐标一致；最少点不足、全共线、H空都明确复核；IoU、角点误差是离线指标，运行时不可偷看 GT。

## 扩展思考

改变 RANSAC 1/3/5 px 门槛并构造离群点贴近真实映射的情况；讨论强透视和非平面起伏下单应性假设的失效。

## 结果文件路径

- `runs/demo/d14/student/<run_id>/inliers.png`
- `runs/demo/d14/student/<run_id>/projected_roi.png`
- `runs/demo/d14/student/<run_id>/geometry.csv`
- 本次运行归档：`runs/demo/d14/student/<run_id>/run.json`；最近一次学生结果：`runs/demo/d14/student/latest/`。
- 如果是教学、仿真或回放结果，应保留对应 DEMO/FIXTURE/TEACHING/REPLAY 标签；真实模型/设备未运行时写 NOT_RUN。

## 运行命令

```powershell
python lab.py start 14
python lab.py run 14
python lab.py check 14
python lab.py hint 14 1
python lab.py hint 14 2
python lab.py hint 14 3
python lab.py run 14 --ref
python lab.py check 14 --ref
```

## 口述题

为什么定位失败不能把空 ROI 当作「未发现缺陷」？

## 不看答案重写的小任务

只改一个输入条件或参数，独立构造新夹具；先写预期，再运行并将输入、预期、实际、差异和对应结果文件路径记入 `work/d14/notes.md`。不要把参考实现直接复制到练习区。
