# D03　比较全局阈值与黑帽变换

**今天解决的问题**：比较全局阈值和黑帽响应。

**一个原理**：blackhat = closing - image，暗缺陷变成高响应。

**开始前先猜**：轨面左暗右亮时，一个灰度阈值会把哪一侧的正常背景也圈出来？

## 课程边界

- 可独立启动：是。前置只要求基础环境和本课固定夹具，不把上游课程当作硬依赖。
- 主要编辑文件：`work/d03/task.cpp`
- 主要 TODO：segmentDark, blackhatResponse
- 参考边界：reference/ 仅由显式 --ref 构建和运行，产物写入 runs/.../ref；不覆盖 student/work/notes/params，starter 中的 TODO 不调用 reference，参考通过不改变学生进度；演示、仿真、教学模型和回放数字必须标注 DEMO/FIXTURE/TEACHING/REPLAY。

## 120 分钟动作

1. **00–15 分钟**：运行 `python lab.py start 03`，阅读本页、`work/d03/notes.md` 和参数文件，写下预测。
2. **15–35 分钟**：打开主文件，找到 TODO，先用本课 `tests/` 中的固定夹具手算一个最小例子。
3. **35–55 分钟**：只实现第一个 TODO，运行 `python lab.py run 03`，记录输出目录和第一个差异。
4. **55–80 分钟**：实现其余 TODO，遇到阻塞按 `python lab.py hint 03 1`、`2`、`3` 逐级查看。
5. **80–105 分钟**：运行 `python lab.py check 03`，将失败样本、数值和中间产物写进 notes.md。
6. **105–120 分钟**：运行 `python lab.py run 03 --ref` 与 `python lab.py check 03 --ref`，只比较解释和独立夹具，不复制参考代码。

## 命令清单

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

## 本课验收

toy 序列中心黑帽为 70，严格大于 70 不选中

## 口述题

轨面左暗右亮时，一个灰度阈值会把哪一侧的正常背景也圈出来？

## 不看答案重写的小任务

用新的坐标、尺寸或顺序再构造一个同类夹具，并把输入、预期、实际和差异写入 `work/d03/notes.md`。参考路径通过不改变学生进度。
