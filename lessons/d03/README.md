# D03　比较全局阈值与黑帽变换

## 先看完整源码

本课完整源码位于 [`solution/solution.cpp`](solution/solution.cpp)。先按本页理解问题、原理、输入和输出，再打开这个文件，从 `main` 或入口函数开始顺着调用阅读。

直接运行完整源码：

```powershell
.\run_solution.ps1 -Day 3
```

结果默认写入 `runs/solutions/d03/`。`work/d03/` 是可选跟练骨架，只有你想自己重写时才打开。

**课程规格来源**：[`docs/机器视觉与检测_25天实战与学习仓库指南.md#d03`](../../docs/机器视觉与检测_25天实战与学习仓库指南.md#d03)。

## 问题背景

比较照度渐变下的全局反向阈值与黑帽响应，理解结构元素尺度和方向如何决定暗缺陷是否突出。

## 核心原理与公式

闭运算 close(I)=erode(dilate(I))；黑帽 BH=close(I)−I。对 BH 用普通阈值 response>T；不是再次反向阈值。

## 输入与输出

**输入**：均匀光照、渐变光照、反光各一张；全局阈值 70/100/130；矩形核 5×5、15×15、9×3、3×9；响应阈值 10/20/30。

**输出**：response.png、binary.png、sweep.csv；实验命名标明 blackhat/tophat、核形状和阈值。

## 六个学习阶段

### 1. 00–15 分钟

挑均匀光照、渐变光照、反光各一张图。先画出你期望留下的区域，标注暗缺陷与亮缺陷的区别。

### 2. 15–35 分钟

在 8 位灰度图上用 `THRESH_BINARY_INV` 做全局基线。试 70、100、130 三档，记录候选占 ROI 的比例。阈值是教学起点。

### 3. 35–55 分钟

自己用膨胀再腐蚀构造灰度闭运算。用 `闭运算结果 − 原图` 得到黑帽响应，和 `morphologyEx(..., MORPH_BLACKHAT, ...)` 做逐像素差分。核、锚点、边界处理保持一致。

### 4. 55–80 分钟

比较 5×5、15×15 矩形核。再把核改成 9×3 和 3×9，观察哪一个能跨过竖直划痕。保持其他条件不变。

### 5. 80–100 分钟

对黑帽响应使用普通二值阈值，例如 10、20、30。亮斑另试顶帽 `原图 − 开运算结果`。把处理方向写进输出文件名。

### 6. 100–120 分钟

导出 `response.png`、`binary.png`、`sweep.csv`。选一张黑帽改善结果的样本和一张仍然失败的样本，给出理由。若无改善，保留观察结果。

## 代码阅读顺序

1. 先读本页的 I/O、验收边界和当前配置，再打开课程完整源码 `solution/solution.cpp`，确认数据类型、坐标系/单位和错误状态约定。
2. 沿调用顺序阅读：读取灰度 ROI → `segmentDark` → 闭运算实现与 `morphologyEx(MORPH_BLACKHAT)` → `blackhatResponse` → 响应阈值 → 导出 sweep。
3. 对照 `lessons/d03/tests/` 中独立构造的夹具，先手算预期，再查看对应断言与失败分支。
4. 运行自己的实现后读 `runs/demo/d03/student/<run_id>/` 的逐步产物；最后才显式比较 `lessons/d03/reference/`，不复制参考答案。

## 预期观察

- 局部暗线在闭运算背景中形成高响应；改变核方向可改变跨越竖线的效果；饱和反光不能由单纯黑帽保证解决。
- 指南验收原文：灰度邻域 `[100,100,30,100,100]` 用水平 3×1 平坦核闭运算后，中心黑帽响应为 70。响应阈值为 70 且使用严格大于时，中心输出为 0。

## 常见错误

- 黑帽响应已将暗异常变亮，误用 `THRESH_BINARY_INV` 会选错；核、anchor、边界默认值不同会使手写闭运算对不上；核过小填不平缺陷，过大混入背景。
- 指南特别提醒：黑帽已经把暗异常转成高响应，再用反向阈值会选中背景。打印中心像素的原值、响应和二值结果。

## 验收解释

序列 [100,100,30,100,100] 用水平 3×1 平坦核闭运算后中心为 100，BH=70；严格 `>70` 输出 0，严格 `>69` 输出 255。

## 扩展思考

把核宽度/方向与候选线宽、长度做二维扫描；加入亮斑时用顶帽 `I−open(I)`，讨论单一响应图如何覆盖两种极性的异常。

## 结果文件路径

- `runs/demo/d03/student/<run_id>/response.png`
- `runs/demo/d03/student/<run_id>/binary.png`
- `runs/demo/d03/student/<run_id>/sweep.csv`
- 本次运行归档：`runs/demo/d03/student/<run_id>/run.json`；最近一次学生结果：`runs/demo/d03/student/latest/`。
- 如果是教学、仿真或回放结果，应保留对应 DEMO/FIXTURE/TEACHING/REPLAY 标签；真实模型/设备未运行时写 NOT_RUN。

## 运行命令

```powershell
python lab.py start 03
python lab.py run 03
python lab.py check 03
python lab.py hint 03 1
python lab.py hint 03 2
python lab.py hint 03 3
python lab.py run 03 --ref
python lab.py check 03 --ref
```

## 口述题

结构元素的尺寸应和缺陷的哪个几何量对应？

## 不看答案重写的小任务

只改一个输入条件或参数，独立构造新夹具；先写预期，再运行并将输入、预期、实际、差异和对应结果文件路径记入 `work/d03/notes.md`。不要把参考实现直接复制到练习区。
