# D02　看清光照、噪声和滤波分别改变了什么

**今天解决的问题**：比较光照、噪声和滤波对细划痕的影响。

**一个原理**：中值滤波按邻域排序，5x5 中 20 个背景值会压过 5 个细线值。

**开始前先猜**：对一条只有 1 像素宽的黑线做 5x5 中值滤波，线会更清楚还是消失？

## 课程边界

- 可独立启动：是。前置只要求基础环境和本课固定夹具，不把上游课程当作硬依赖。
- 主要编辑文件：`work/d02/task.cpp`
- 主要 TODO：summarizeGray, compareFilters
- 参考边界：reference/ 仅由显式 --ref 构建和运行，产物写入 runs/.../ref；不覆盖 student/work/notes/params，starter 中的 TODO 不调用 reference，参考通过不改变学生进度；演示、仿真、教学模型和回放数字必须标注 DEMO/FIXTURE/TEACHING/REPLAY。

## 120 分钟动作

1. **00–15 分钟**：运行 `python lab.py start 02`，阅读本页、`work/d02/notes.md` 和参数文件，写下预测。
2. **15–35 分钟**：打开主文件，找到 TODO，先用本课 `tests/` 中的固定夹具手算一个最小例子。
3. **35–55 分钟**：只实现第一个 TODO，运行 `python lab.py run 02`，记录输出目录和第一个差异。
4. **55–80 分钟**：实现其余 TODO，遇到阻塞按 `python lab.py hint 02 1`、`2`、`3` 逐级查看。
5. **80–105 分钟**：运行 `python lab.py check 02`，将失败样本、数值和中间产物写进 notes.md。
6. **105–120 分钟**：运行 `python lab.py run 02 --ref` 与 `python lab.py check 02 --ref`，只比较解释和独立夹具，不复制参考代码。

## 命令清单

```powershell
python lab.py start 02
python lab.py run 02
python lab.py check 02
python lab.py hint 02 1
python lab.py hint 02 2
python lab.py hint 02 3
python lab.py run 02 --ref
python lab.py check 02 --ref
```

## 本课验收

统计和剖面可复核；5x5 toy median 为 200

## 口述题

对一条只有 1 像素宽的黑线做 5x5 中值滤波，线会更清楚还是消失？

## 不看答案重写的小任务

用新的坐标、尺寸或顺序再构造一个同类夹具，并把输入、预期、实际和差异写入 `work/d02/notes.md`。参考路径通过不改变学生进度。
