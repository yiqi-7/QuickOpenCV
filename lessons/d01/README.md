# D01　从一张图到一批图

**课程规格来源**：[`docs/机器视觉与检测_25天实战与学习仓库指南.md#d01`](../../docs/机器视觉与检测_25天实战与学习仓库指南.md#d01)。

## 问题背景

把单张预览扩成可核对的离线批处理：每个清单输入都必须在结果表留痕，坏图不能悄悄消失。

## 核心原理与公式

灰度近似 Y=0.114B+0.587G+0.299R；ROI 局部点 (x,y) 回原图为 (x+x0,y+y0)。`cv::Mat roi=image(rect)` 与原图共享存储，`clone()` 才是独立副本。

## 输入与输出

**输入**：demo 清单中的 20 张开发图（正常、暗划痕、反光）和单独的损坏输入；轨面 ROI 配置。路径按清单文件所在目录解析。

**输出**：逐图 raw.png、gray.png、mask.png、overlay.png；汇总 batch.csv，每个输入恰一行，坏图状态 READ_ERROR/REVIEW。

## 六个学习阶段

### 1. 00–15 分钟

跑 `python lab.py start 01`。打开清单，找到一张正常图、一张暗划痕图和一张有强反光的图。只看开发组，记下各自 ID。

### 2. 15–35 分钟

跟进 `main → 读取配置 → 读取清单 → loadFrame`。用 `cv::imread` 读取彩色图，先检查 `empty()`，再打印 `cols、rows、channels()、type()`。区分宽高与行列。

### 3. 35–55 分钟

用 `cv::Rect(x,y,w,h)` 从原图截取轨面。先验证宽高为正、矩形未越界。把 ROI 复制一份做实验，分别修改共享视图和 `clone()` 的副本，观察原图是否变化。

### 4. 55–80 分钟

用 `COLOR_BGR2GRAY` 转灰度，先用固定反向阈值看暗区域。把掩膜回贴到整图相应位置，只对候选像素着色。保存 `raw.png`、`gray.png`、`mask.png`、`overlay.png`。

### 5. 80–105 分钟

遍历 20 张开发图和独立的坏图。按 ID 保存文件，每条输入写一行 `batch.csv`。坏图记 `READ_ERROR` 和 `REVIEW`，继续下一条。输出写入失败也要报错。

### 6. 105–120 分钟

跑 `python lab.py check 01`。手算输入数与结果行数，打开表现最差的一张图，在笔记中圈出问题源头。初步掩膜仅供预览，尚未判定的好图记 `PENDING`。

## 先看完整源码

本课完整源码位于 [`solution/solution.cpp`](solution/solution.cpp)。先按本页理解输入、输出和错误状态，再打开这个文件，从 `main` 开始顺着函数调用阅读。直接运行：

```powershell
.\\run_solution.ps1 -Day 1
```

结果写入 `runs/solutions/d01/`。`work/d01/task.cpp` 是可选跟练骨架，只有你想自己重写时才打开。

## 代码阅读顺序

1. 先读本页的 I/O、验收边界和当前配置，再打开课程完整源码 `solution/solution.cpp`，确认数据类型、坐标系/单位和错误状态约定。
2. 沿调用顺序阅读：`main` → 配置与清单解析 → `loadFrame` → ROI / 灰度 / 阈值 → `makePreview` → `runBatch` → CSV 与图像写出；最后看 tests 的坏图夹具。
3. 对照 `lessons/d01/tests/` 中独立构造的夹具，先手算预期，再查看对应断言与失败分支。
4. 运行自己的实现后读 `runs/demo/d01/student/<run_id>/` 的逐步产物；最后才显式比较 `lessons/d01/reference/`，不复制参考答案。

## 预期观察

- 20 次读取成功、1 次读取失败，结果 21 行；mask 先是预览候选，不能把 PENDING 当成最终 OK/NG；共享 ROI 修改会影响源图。
- 指南验收原文：默认演示得到 21 行，20 次成功读图、1 次可追溯的读取失败。故障样本独立于准确率评估。即使从不同工作目录启动，也能按清单根目录解析路径。

## 常见错误

- 不要用 `!image.data` 替代 `empty()`；检查 ROI 正宽高和边界；整图叠加必须给 ROI 掩膜加回 x0/y0；相对路径锚定清单而非当前工作目录；写图失败须报错。
- 指南特别提醒：掩膜尺寸只有 ROI 大，叠加却用整图索引。先打印两个尺寸与 ROI 左上角，再核对回贴偏移。

## 验收解释

演示验收为 21 行 = 20 成功 + 1 条可追溯 READ_ERROR/REVIEW。计数覆盖每个清单项，故障样本不计准确率；从另一 cwd 解析相同路径。

## 扩展思考

若坏图连续出现或输出盘写满，批处理应继续到什么边界？给状态枚举和可追溯字段，并用第二条故障记录验证。

## 结果文件路径

- `runs/demo/d01/student/<run_id>/batch.csv`
- `runs/demo/d01/student/<run_id>/<id>/raw.png`
- `runs/demo/d01/student/<run_id>/<id>/gray.png`
- `runs/demo/d01/student/<run_id>/<id>/mask.png`
- `runs/demo/d01/student/<run_id>/<id>/overlay.png`
- 本次运行归档：`runs/demo/d01/student/<run_id>/run.json`；最近一次学生结果：`runs/demo/d01/student/latest/`。
- 如果是教学、仿真或回放结果，应保留对应 DEMO/FIXTURE/TEACHING/REPLAY 标签；真实模型/设备未运行时写 NOT_RUN。

## 运行命令

```powershell
python lab.py start 01
python lab.py run 01
python lab.py check 01
python lab.py hint 01 1
python lab.py hint 01 2
python lab.py hint 01 3
python lab.py run 01 --ref
python lab.py check 01 --ref
```

## 口述题

为什么 `cv::Mat roi = image(rect)` 后画框可能改掉接下来要处理的原图？

## 不看答案重写的小任务

只改一个输入条件或参数，独立构造新夹具；先写预期，再运行并将输入、预期、实际、差异和对应结果文件路径记入 `work/d01/notes.md`。不要把参考实现直接复制到练习区。
