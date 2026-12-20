# D12　做固定 ROI、边界和模板三条基线

**今天解决的问题**：比较固定、边界和模板定位。

**一个原理**：模板峰是匹配窗口左上角，要扣除模板在参考图中的偏移。

**开始前先猜**：同一个工件只有平移时，哪种方法最简单？工件旋转后，单一模板会怎样？

## 课程边界

- 可独立启动：是。前置只要求基础环境和本课固定夹具，不把上游课程当作硬依赖。
- 主要编辑文件：`work/d12/task.cpp`
- 主要 TODO：locateEdges, locateTemplate
- 参考边界：reference/ 仅由显式 --ref 构建和运行，产物写入 runs/.../ref；不覆盖 student/work/notes/params，starter 中的 TODO 不调用 reference，参考通过不改变学生进度；演示、仿真、教学模型和回放数字必须标注 DEMO/FIXTURE/TEACHING/REPLAY。

## 120 分钟动作

1. **00–15 分钟**：运行 `python lab.py start 12`，阅读本页、`work/d12/notes.md` 和参数文件，写下预测。
2. **15–35 分钟**：打开主文件，找到 TODO，先用本课 `tests/` 中的固定夹具手算一个最小例子。
3. **35–55 分钟**：只实现第一个 TODO，运行 `python lab.py run 12`，记录输出目录和第一个差异。
4. **55–80 分钟**：实现其余 TODO，遇到阻塞按 `python lab.py hint 12 1`、`2`、`3` 逐级查看。
5. **80–105 分钟**：运行 `python lab.py check 12`，将失败样本、数值和中间产物写进 notes.md。
6. **105–120 分钟**：运行 `python lab.py run 12 --ref` 与 `python lab.py check 12 --ref`，只比较解释和独立夹具，不复制参考代码。

## 命令清单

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

## 本课验收

纯平移 ROI 恢复正确；常量或过大模板明确失败

## 口述题

同一个工件只有平移时，哪种方法最简单？工件旋转后，单一模板会怎样？

## 不看答案重写的小任务

用新的坐标、尺寸或顺序再构造一个同类夹具，并把输入、预期、实际和差异写入 `work/d12/notes.md`。参考路径通过不改变学生进度。
