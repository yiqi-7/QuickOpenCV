# D17　统一两条路线的图像级判定

**今天解决的问题**：把传统响应和模型分数映射到同一图像级判定。

**一个原理**：先恢复尺寸和激活含义，再用最大连通域规则；错误状态优先。

**开始前先猜**：一个孤立像素置信度 0.99，是否足以整图判 NG？

## 课程边界

- 可独立启动：是。前置只要求基础环境和本课固定夹具，不把上游课程当作硬依赖。
- 主要编辑文件：`work/d17/task.cpp`
- 主要 TODO：restoreScore, binarizeScore, evaluateImage
- 参考边界：reference/ 仅由显式 --ref 构建和运行，产物写入 runs/.../ref；不覆盖 student/work/notes/params，starter 中的 TODO 不调用 reference，参考通过不改变学生进度；演示、仿真、教学模型和回放数字必须标注 DEMO/FIXTURE/TEACHING/REPLAY。

## 120 分钟动作

1. **00–15 分钟**：运行 `python lab.py start 17`，阅读本页、`work/d17/notes.md` 和参数文件，写下预测。
2. **15–35 分钟**：打开主文件，找到 TODO，先用本课 `tests/` 中的固定夹具手算一个最小例子。
3. **35–55 分钟**：只实现第一个 TODO，运行 `python lab.py run 17`，记录输出目录和第一个差异。
4. **55–80 分钟**：实现其余 TODO，遇到阻塞按 `python lab.py hint 17 1`、`2`、`3` 逐级查看。
5. **80–105 分钟**：运行 `python lab.py check 17`，将失败样本、数值和中间产物写进 notes.md。
6. **105–120 分钟**：运行 `python lab.py run 17 --ref` 与 `python lab.py check 17 --ref`，只比较解释和独立夹具，不复制参考代码。

## 命令清单

```powershell
python lab.py start 17
python lab.py run 17
python lab.py check 17
python lab.py hint 17 1
python lab.py hint 17 2
python lab.py hint 17 3
python lab.py run 17 --ref
python lab.py check 17 --ref
```

## 本课验收

面积 7/8、T=10 按最大块判 OK；坏状态 REVIEW

## 口述题

一个孤立像素置信度 0.99，是否足以整图判 NG？

## 不看答案重写的小任务

用新的坐标、尺寸或顺序再构造一个同类夹具，并把输入、预期、实际和差异写入 `work/d17/notes.md`。参考路径通过不改变学生进度。
