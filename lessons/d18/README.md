# D18　用 15 张玩具样本学会选择阈值

**今天解决的问题**：从四格表和约束选择面积阈值。

**一个原理**：NG 是正类；漏检分母是所有真实 NG，过杀分母是所有真实 OK。

**开始前先猜**：面积门槛从 6 提高到 9，漏检和过杀各朝什么方向变？

## 课程边界

- 可独立启动：是。前置只要求基础环境和本课固定夹具，不把上游课程当作硬依赖。
- 主要编辑文件：`work/d18/task.py`
- 主要 TODO：count_confusion, sweep_area, pick_threshold
- 参考边界：reference/ 仅由显式 --ref 构建和运行，产物写入 runs/.../ref；不覆盖 student/work/notes/params，starter 中的 TODO 不调用 reference，参考通过不改变学生进度；演示、仿真、教学模型和回放数字必须标注 DEMO/FIXTURE/TEACHING/REPLAY。

## 120 分钟动作

1. **00–15 分钟**：运行 `python lab.py start 18`，阅读本页、`work/d18/notes.md` 和参数文件，写下预测。
2. **15–35 分钟**：打开主文件，找到 TODO，先用本课 `tests/` 中的固定夹具手算一个最小例子。
3. **35–55 分钟**：只实现第一个 TODO，运行 `python lab.py run 18`，记录输出目录和第一个差异。
4. **55–80 分钟**：实现其余 TODO，遇到阻塞按 `python lab.py hint 18 1`、`2`、`3` 逐级查看。
5. **80–105 分钟**：运行 `python lab.py check 18`，将失败样本、数值和中间产物写进 notes.md。
6. **105–120 分钟**：运行 `python lab.py run 18 --ref` 与 `python lab.py check 18 --ref`，只比较解释和独立夹具，不复制参考代码。

## 命令清单

```powershell
python lab.py start 18
python lab.py run 18
python lab.py check 18
python lab.py hint 18 1
python lab.py hint 18 2
python lab.py hint 18 3
python lab.py run 18 --ref
python lab.py check 18 --ref
```

## 本课验收

T=2/6/9/12 表格正确；漏检上限 20% 选择 T=6

## 口述题

面积门槛从 6 提高到 9，漏检和过杀各朝什么方向变？

## 不看答案重写的小任务

用新的坐标、尺寸或顺序再构造一个同类夹具，并把输入、预期、实际和差异写入 `work/d18/notes.md`。参考路径通过不改变学生进度。
