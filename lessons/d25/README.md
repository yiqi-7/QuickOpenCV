# D25　用实验证据回答三个面试问题

**今天解决的问题**：用证据讲清标定、指标和同步。

**一个原理**：把实测、模拟、回放和未验证分开；口述质量保持 MANUAL。

**开始前先猜**：项目中你亲自实现、使用仓库提供、仅设计但未验证的部分各有哪些？

## 课程边界

- 可独立启动：是。前置只要求基础环境和本课固定夹具，不把上游课程当作硬依赖。
- 主要编辑文件：`work/d25/task.md`
- 主要 TODO：填写证据表, 完成限时口述, 写项目讲述与局限
- 参考边界：reference/ 仅由显式 --ref 构建和运行，产物写入 runs/.../ref；不覆盖 student/work/notes/params，starter 中的 TODO 不调用 reference，参考通过不改变学生进度；演示、仿真、教学模型和回放数字必须标注 DEMO/FIXTURE/TEACHING/REPLAY。

## 120 分钟动作

1. **00–15 分钟**：运行 `python lab.py start 25`，阅读本页、`work/d25/notes.md` 和参数文件，写下预测。
2. **15–35 分钟**：打开主文件，找到 TODO，先用本课 `tests/` 中的固定夹具手算一个最小例子。
3. **35–55 分钟**：只实现第一个 TODO，运行 `python lab.py run 25`，记录输出目录和第一个差异。
4. **55–80 分钟**：实现其余 TODO，遇到阻塞按 `python lab.py hint 25 1`、`2`、`3` 逐级查看。
5. **80–105 分钟**：运行 `python lab.py check 25`，将失败样本、数值和中间产物写进 notes.md。
6. **105–120 分钟**：运行 `python lab.py run 25 --ref` 与 `python lab.py check 25 --ref`，只比较解释和独立夹具，不复制参考代码。

## 命令清单

```powershell
python lab.py start 25
python lab.py run 25
python lab.py check 25
python lab.py hint 25 1
python lab.py hint 25 2
python lab.py hint 25 3
python lab.py run 25 --ref
python lab.py check 25 --ref
```

## 本课验收

结构和证据路径可检查；未验证数字标 NOT_RUN；口述不自动满分

## 口述题

项目中你亲自实现、使用仓库提供、仅设计但未验证的部分各有哪些？

## 不看答案重写的小任务

用新的坐标、尺寸或顺序再构造一个同类夹具，并把输入、预期、实际和差异写入 `work/d25/notes.md`。参考路径通过不改变学生进度。
