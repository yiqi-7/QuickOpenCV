# D12　做固定 ROI、边界和模板三条基线

## 自己打开代码并编写

本课不是选择器式学习。先读完本页，再在 VSCode 文件树中打开学生代码：`work/d12/task.cpp`。按照本页“代码阅读顺序”自己补齐函数、保存并观察编译器提示。

C++ 课完成一轮修改后，在仓库根目录运行：

```powershell
./build.ps1 -Lesson 12 -LessonRun
```

输出路径和要观察的文件写在本页“结果文件路径”。每次修改一个小点，运行一次，再把预测、实际和差异记入 `work/d12/notes.md`。

完成自己的版本后，再打开参考源码 [`solution/solution.cpp`](solution/solution.cpp) 对照。参考源码用于复盘，不是开始学习时要先看的文件。

## 问题背景

在固定位置、轨面边界、模板匹配三种复杂度之间建立可比较的 ROI 定位基线。

## 核心原理与公式

模板匹配峰给出匹配窗口左上角；工件位移=峰坐标−模板参考位置，随后将位移施加到 ROI。

## 输入与输出

**输入**：D11参考 ROI、18个扰动目标图；Canny 边界参数；稳定、有方差的纹理模板及搜索图。

**输出**：edge_fit.png、score_map.png、roi_baselines.csv（方法、IoU、失败原因、时间）。

## 六个学习阶段

### 1. 00–15 分钟

先将参考 ROI 原样放到目标图。它是最简单的基线。记下 18 个案例的定位 IoU。

### 2. 15–40 分钟

灰度化后用 `Canny` 取边。初试 50、150 两个阈值。根据轨面方向筛选长轮廓或线段，拟合左右边界。对水平轨面相应调整方向。

### 3. 40–60 分钟

检查边界间距为正、宽度在开发样本的合理范围、左右边界没有交叉。缺一侧时记录 `ROI_FAIL`，不要默默改成满图。

### 4. 60–80 分钟

截一块有独特纹理的稳定模板，记录它相对于轨面原点的偏移。用 `matchTemplate` 与 `TM_CCOEFF_NORMED` 找最大响应，检查模板方差和尺寸。近常量模板直接拒绝。

### 5. 80–100 分钟

试纯平移、旋转、遮挡。将最佳模板位置减去模板在参考图中的位置，得到位移后再移整块 ROI。屏蔽最佳峰邻域再找次峰，观察重复纹理造成的歧义。

### 6. 100–120 分钟

保存 `edge_fit.png`、`score_map.png`、`roi_baselines.csv`，列出每种方法的 IoU、失败原因和耗时。固定 ROI 的无变化耗时也按同一测量范围记录。

## 代码阅读顺序

1. 先读本页的 I/O、验收边界和当前配置，再打开学生代码 `work/solution.cpp`，确认数据类型、坐标系/单位和错误状态约定。
2. 沿调用顺序阅读：固定 ROI baseline → `locateEdges`/Canny与边界合法性 → `locateTemplate`/峰和次峰 → ROI 位移 → CSV。
3. 对照 `lessons/d12/tests/` 中独立构造的夹具，先手算预期，再查看对应断言与失败分支。
4. 运行自己的实现后读 `runs/demo/d12/student/<run_id>/` 的逐步产物；最后才显式比较 `lessons/d12/reference/`，不复制参考答案。

## 预期观察

- 模板原点(60,45)到(72,39)，参考 ROI 左上(30,20)回到(42,14)；常量/过大模板失败；重复纹理会出现竞争峰。
- 指南验收原文：模板原点 (60,45) 移到 (72,39) 时，参考 ROI 左上角 (30,20) 应移到 (42,14)。常量模板或大于搜索图的模板得到明确失败状态。

## 常见错误

- 峰点当成工件中心而未扣模板偏移；目标/参考方向颠倒；近常量模板归一化不稳定；缺边界却静默退化成满图；忽略次峰歧义。
- 指南特别提醒：模板峰值坐标是匹配窗口左上角。直接用它当工件中心，会引入固定偏移。

## 验收解释

纯平移用例恢复准确；对常量模板和大于搜索图模板明确 ROI_FAIL；同一批案例记录成功率和失败，不只给成功 IoU 均值。

## 扩展思考

为模板最佳峰和次峰定义歧义拒绝条件；结合相机安装稳定性解释什么时候保留最简单 fixed ROI 更合适。

## 结果文件路径

- `runs/demo/d12/student/<run_id>/edge_fit.png`
- `runs/demo/d12/student/<run_id>/score_map.png`
- `runs/demo/d12/student/<run_id>/roi_baselines.csv`
- 本次运行归档：`runs/demo/d12/student/<run_id>/run.json`；最近一次学生结果：`runs/demo/d12/student/latest/`。
- 如果是教学、仿真或回放结果，应保留对应 DEMO/FIXTURE/TEACHING/REPLAY 标签；真实模型/设备未运行时写 NOT_RUN。

## 运行命令

```powershell
python lab.py start 12
python lab.py run 12
python lab.py check 12
python lab.py hint 12 1
python lab.py hint 12 2
python lab.py hint 12 3
python lab.py run 12 --ref
python lab.py check 12 --ref
```

## 口述题

面对重复排列的螺栓，即使得分很高，如何发现模板可能匹配错了位置？

## 不看答案重写的小任务

只改一个输入条件或参数，独立构造新夹具；先写预期，再运行并将输入、预期、实际、差异和对应结果文件路径记入 `work/d12/notes.md`。不要把参考实现直接复制到练习区。
