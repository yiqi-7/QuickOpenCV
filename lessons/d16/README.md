# D16　先审计样本，再比较两条路线

**今天解决的问题**：审计清单、分组和 RGB-D 配对。

**一个原理**：按 ID join，不依赖两个目录排序；重复、漏配、跨组和 UNKNOWN 都要报告。

**开始前先猜**：两张相邻帧分别进入调参组和留出组，结果可能过于乐观的原因是什么？

## 课程边界

- 可独立启动：是。前置只要求基础环境和本课固定夹具，不把上游课程当作硬依赖。
- 主要编辑文件：`work/d16/task.py`
- 主要 TODO：audit_manifest, check_groups, align_ids
- 参考边界：reference/ 仅由显式 --ref 构建和运行，产物写入 runs/.../ref；不覆盖 student/work/notes/params，starter 中的 TODO 不调用 reference，参考通过不改变学生进度；演示、仿真、教学模型和回放数字必须标注 DEMO/FIXTURE/TEACHING/REPLAY。

## 120 分钟动作

1. **00–15 分钟**：运行 `python lab.py start 16`，阅读本页、`work/d16/notes.md` 和参数文件，写下预测。
2. **15–35 分钟**：打开主文件，找到 TODO，先用本课 `tests/` 中的固定夹具手算一个最小例子。
3. **35–55 分钟**：只实现第一个 TODO，运行 `python lab.py run 16`，记录输出目录和第一个差异。
4. **55–80 分钟**：实现其余 TODO，遇到阻塞按 `python lab.py hint 16 1`、`2`、`3` 逐级查看。
5. **80–105 分钟**：运行 `python lab.py check 16`，将失败样本、数值和中间产物写进 notes.md。
6. **105–120 分钟**：运行 `python lab.py run 16 --ref` 与 `python lab.py check 16 --ref`，只比较解释和独立夹具，不复制参考代码。

## 命令清单

```powershell
python lab.py start 16
python lab.py run 16
python lab.py check 16
python lab.py hint 16 1
python lab.py hint 16 2
python lab.py hint 16 3
python lab.py run 16 --ref
python lab.py check 16 --ref
```

## 本课验收

五类异常都有明确诊断；无独立留出集写 NO_INDEPENDENT_HOLDOUT

## 口述题

两张相邻帧分别进入调参组和留出组，结果可能过于乐观的原因是什么？

## 不看答案重写的小任务

用新的坐标、尺寸或顺序再构造一个同类夹具，并把输入、预期、实际和差异写入 `work/d16/notes.md`。参考路径通过不改变学生进度。
