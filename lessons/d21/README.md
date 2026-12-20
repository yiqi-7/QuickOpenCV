# D21　画出触发、曝光、传输与收帧的时间线

**今天解决的问题**：区分曝光时间与到达时间。

**一个原理**：网络延迟可以改变到达差但不改变曝光差；不同 clock_id 不能直接相减。

**开始前先猜**：两张图在主机上恰好同时收到，它们是否一定同时曝光？

## 课程边界

- 可独立启动：是。前置只要求基础环境和本课固定夹具，不把上游课程当作硬依赖。
- 主要编辑文件：`work/d21/task.py`
- 主要 TODO：make_events, compare_clocks
- 参考边界：reference/ 仅由显式 --ref 构建和运行，产物写入 runs/.../ref；不覆盖 student/work/notes/params，starter 中的 TODO 不调用 reference，参考通过不改变学生进度；演示、仿真、教学模型和回放数字必须标注 DEMO/FIXTURE/TEACHING/REPLAY。

## 120 分钟动作

1. **00–15 分钟**：运行 `python lab.py start 21`，阅读本页、`work/d21/notes.md` 和参数文件，写下预测。
2. **15–35 分钟**：打开主文件，找到 TODO，先用本课 `tests/` 中的固定夹具手算一个最小例子。
3. **35–55 分钟**：只实现第一个 TODO，运行 `python lab.py run 21`，记录输出目录和第一个差异。
4. **55–80 分钟**：实现其余 TODO，遇到阻塞按 `python lab.py hint 21 1`、`2`、`3` 逐级查看。
5. **80–105 分钟**：运行 `python lab.py check 21`，将失败样本、数值和中间产物写进 notes.md。
6. **105–120 分钟**：运行 `python lab.py run 21 --ref` 与 `python lab.py check 21 --ref`，只比较解释和独立夹具，不复制参考代码。

## 命令清单

```powershell
python lab.py start 21
python lab.py run 21
python lab.py check 21
python lab.py hint 21 1
python lab.py hint 21 2
python lab.py hint 21 3
python lab.py run 21 --ref
python lab.py check 21 --ref
```

## 本课验收

两种相反案例可构造；异时基明确标记

## 口述题

两张图在主机上恰好同时收到，它们是否一定同时曝光？

## 不看答案重写的小任务

用新的坐标、尺寸或顺序再构造一个同类夹具，并把输入、预期、实际和差异写入 `work/d21/notes.md`。参考路径通过不改变学生进度。
