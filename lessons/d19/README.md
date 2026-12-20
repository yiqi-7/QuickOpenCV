# D19　验证 Python 与 C++ 是否算出同一个结果

**今天解决的问题**：逐阶段比较张量和回放结果。

**一个原理**：先检查字节数、形状、布局和 dtype，再比较数值。

**开始前先猜**：Python 和 C++ 的叠加图看起来一样，能说明输入张量和模型输出完全一致吗？

## 课程边界

- 可独立启动：是。前置只要求基础环境和本课固定夹具，不把上游课程当作硬依赖。
- 主要编辑文件：`work/d19/task.cpp`
- 主要 TODO：loadTensor, compareTensor, runOrt (optional)
- 参考边界：reference/ 仅由显式 --ref 构建和运行，产物写入 runs/.../ref；不覆盖 student/work/notes/params，starter 中的 TODO 不调用 reference，参考通过不改变学生进度；演示、仿真、教学模型和回放数字必须标注 DEMO/FIXTURE/TEACHING/REPLAY。

## 120 分钟动作

1. **00–15 分钟**：运行 `python lab.py start 19`，阅读本页、`work/d19/notes.md` 和参数文件，写下预测。
2. **15–35 分钟**：打开主文件，找到 TODO，先用本课 `tests/` 中的固定夹具手算一个最小例子。
3. **35–55 分钟**：只实现第一个 TODO，运行 `python lab.py run 19`，记录输出目录和第一个差异。
4. **55–80 分钟**：实现其余 TODO，遇到阻塞按 `python lab.py hint 19 1`、`2`、`3` 逐级查看。
5. **80–105 分钟**：运行 `python lab.py check 19`，将失败样本、数值和中间产物写进 notes.md。
6. **105–120 分钟**：运行 `python lab.py run 19 --ref` 与 `python lab.py check 19 --ref`，只比较解释和独立夹具，不复制参考代码。

## 命令清单

```powershell
python lab.py start 19
python lab.py run 19
python lab.py check 19
python lab.py hint 19 1
python lab.py hint 19 2
python lab.py hint 19 3
python lab.py run 19 --ref
python lab.py check 19 --ref
```

## 本课验收

相同 f32 字节精确一致；故意布局错误可检测；真实模型未跑写 NOT_RUN

## 口述题

Python 和 C++ 的叠加图看起来一样，能说明输入张量和模型输出完全一致吗？

## 不看答案重写的小任务

用新的坐标、尺寸或顺序再构造一个同类夹具，并把输入、预期、实际和差异写入 `work/d19/notes.md`。参考路径通过不改变学生进度。
