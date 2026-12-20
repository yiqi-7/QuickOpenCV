# D04　把一片白色像素变成可追溯的判断

## 自己打开代码并编写

本课不是选择器式学习。先读完本页，再在 VSCode 文件树中打开学生代码：`work/d04/task.cpp`。按照本页“代码阅读顺序”自己补齐函数、保存并观察编译器提示。

C++ 课完成一轮修改后，在仓库根目录运行：

```powershell
./build.ps1 -Lesson 4 -LessonRun
```

输出路径和要观察的文件写在本页“结果文件路径”。每次修改一个小点，运行一次，再把预测、实际和差异记入 `work/d04/notes.md`。

完成自己的版本后，再打开参考源码 [`solution/solution.cpp`](solution/solution.cpp) 对照。参考源码用于复盘，不是开始学习时要先看的文件。

## 问题背景

将候选二值像素变为有坐标、有面积、有状态依据的图像级检测结果。

## 核心原理与公式

连通域面积是前景像素计数；背景标签 0 不参加统计。决策：status!=SUCCESS → REVIEW；否则 max_area_px≥T → NG，否则 OK。

## 输入与输出

**输入**：8 位单通道候选掩膜；核尺寸、连通方式、像素阈值和面积阈值 T>0；ROI 左上偏移。

**输出**：components.csv、overlay.png、predictions.csv；组件框和质心用整图坐标。

## 六个学习阶段

### 1. 00–20 分钟

对同一二值图分别尝试原样、3×3 开运算、3×3 闭运算和先开后闭。把每一步保存，观察细线断裂、孔洞被填和相邻块合并。

### 2. 20–40 分钟

调用 `connectedComponentsWithStats`，输入为 8 位单通道。跳过编号 0 的背景。读取面积、左上角、宽高和质心。先打印每个区域，检查计数。

### 3. 40–60 分钟

用 `findContours` 额外描出边界。比较连通域像素数与 `contourArea`，说明为何细线两者不同。本课程用前者做面积判定。

### 4. 60–80 分钟

框和质心加上 ROI 的左上角偏移，映射回原图。拿一个贴边目标验证坐标。没有前景时最大面积定义为 0。

### 5. 80–100 分钟

把核尺寸、连通方式、像素阈值和面积阈值写入配置。处理成功且 `max_area_px >= area_threshold_px` 时判 NG，否则判 OK。面积阈值要求大于 0，错误状态优先转复核。

### 6. 100–120 分钟

保存 `components.csv`、`overlay.png`、`predictions.csv`。测试最大面积比阈值小 1、恰好相等、大 1 三种情况，检查状态和预测。

## 代码阅读顺序

1. 先读本页的 I/O、验收边界和当前配置，再打开学生代码 `work/solution.cpp`，确认数据类型、坐标系/单位和错误状态约定。
2. 沿调用顺序阅读：阈值掩膜 → `cleanMask` → `measureComponents`（连通域/轮廓对照）→ 坐标还原 → `decide` → CSV/overlay。
3. 对照 `lessons/d04/tests/` 中独立构造的夹具，先手算预期，再查看对应断言与失败分支。
4. 运行自己的实现后读 `runs/demo/d04/student/<run_id>/` 的逐步产物；最后才显式比较 `lessons/d04/reference/`，不复制参考答案。

## 预期观察

- 角接触两点四连通分成两块、八连通合为一块；无前景 max_area=0；局部框 (5,7,8,4) 加 ROI(40,20) 回到(45,27,8,4)。
- 指南验收原文：对角相邻的两个孤立白点在四连通下是 2 块，在八连通下是 1 块。若 ROI 偏移为 (40,20)，局部框 (5,7,8,4) 应回到 (45,27,8,4)。

## 常见错误

- 不要把标签0背景作为最大组件；确认前景极性；`contourArea` 不等于像素计数，细线差异明显；面积刚好等阈值必须按 >=；输入失败优先 REVIEW。
- 指南特别提醒：所有图片都判 NG 时，先检查背景标签是否被当作最大连通域，再查掩膜极性。

## 验收解释

自动夹具检查四连通/八连通、空前景、阈值小1/相等/大1和 ROI 偏移；关键边界是 T 相等也判 NG，状态错误不依赖面积而复核。

## 扩展思考

仅按面积会遗漏细长但像素少的划痕。补一个长宽比/长度特征，说明如何用开发样本选取而不把新规则伪装成已验证标准。

## 结果文件路径

- `runs/demo/d04/student/<run_id>/components.csv`
- `runs/demo/d04/student/<run_id>/overlay.png`
- `runs/demo/d04/student/<run_id>/predictions.csv`
- 本次运行归档：`runs/demo/d04/student/<run_id>/run.json`；最近一次学生结果：`runs/demo/d04/student/latest/`。
- 如果是教学、仿真或回放结果，应保留对应 DEMO/FIXTURE/TEACHING/REPLAY 标签；真实模型/设备未运行时写 NOT_RUN。

## 运行命令

```powershell
python lab.py start 04
python lab.py run 04
python lab.py check 04
python lab.py hint 04 1
python lab.py hint 04 2
python lab.py hint 04 3
python lab.py run 04 --ref
python lab.py check 04 --ref
```

## 口述题

如果细划痕的面积小、长度大，单用面积会漏掉什么？

## 不看答案重写的小任务

只改一个输入条件或参数，独立构造新夹具；先写预期，再运行并将输入、预期、实际、差异和对应结果文件路径记入 `work/d04/notes.md`。不要把参考实现直接复制到练习区。
