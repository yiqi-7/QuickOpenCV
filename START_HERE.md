# RailVisionLab 直接学习入口

这个仓库提供两种模式：

- **源码阅读模式**：先打开每课讲义，再打开同目录 `solution/solution.cpp` 或 `solution/solution.py` 阅读完整源码，最后点击运行；不需要手动编辑 TODO。
- **跟练模式**：打开 `work/dNN/` 中的 starter，自己逐步实现函数，再运行检查。

你当前要求的是直接运行模式。

## 第一次打开

用 VSCode 打开 `F:\Notes\RailVisionLab`，先打开本文件和 `lessons/d01/README.md`。然后在 VSCode 的“运行和调试”或“任务”面板中选择：

- `RailVisionLab: Build All`
- `RailVisionLab: Run D01 Complete`
- `RailVisionLab: Run All Complete Lessons`
- `RailVisionLab: Check All Fixtures`

如果 VSCode 任务面板不可用，在 VSCode 集成终端运行仓库根目录的 `run_course.ps1`，它会自动检查 Python、CMake、OpenCV，生成 demo 数据，构建 C++ 目标并运行指定课程。

## 推荐学习顺序

每一课按这个顺序看和运行：

1. 1. 打开 `lessons/dNN/README.md`，先读问题、原理、公式和输出解释。
2. 打开 `lessons/dNN/solution/` 下的完整源码（C++ 课是 `solution.cpp`，Python 课是 `solution.py`），按 README 中的代码阅读顺序看函数。
3. 在 VSCode 任务面板选择“运行当前课完整源码”，或运行 `run_solution.ps1 -Day NN`，查看 `runs/solutions/dNN/` 或课程 README 指定的结果文件。
4. 回到 README 的“结果解读”和“常见错误”，用输出验证理解。
5. 想自己写时，再运行 `python lab.py start NN`，进入 `work/dNN/` 跟练模式。

## 五个阶段

| 阶段 | 课程 | 重点结果 |
|---|---|---|
| 01 | D01-D05 | 从读图、光照、黑帽、连通域到传统检测复盘 |
| 02 | D06-D10 | 棋盘格、内参、PnP、手眼变换和错配诊断 |
| 03 | D11-D15 | ROI 扰动、边界/模板/特征、RANSAC 和定位接入 |
| 04 | D16-D20 | 清单审计、图像级判定、阈值、张量和延迟 |
| 05 | D21-D25 | 同步时间线、配对、三维/部署、演示和面试证据 |

完成一个阶段后，使用任务 `Stage N: Commit and Push`，它会把当前阶段的学习记录提交到对应的 GitHub 分支。不要手动拼接 Git 命令，也不要提交真实数据、模型权重或运行产物。

## 结果边界

`solutions/` 的数字来自 DEMO、FIXTURE、REPLAY 或 TEACHING 数据，只用于学习算法和接口。真实相机、真实 RGB-D、DCPNet 权重和工业节拍必须另行实测，并在报告中标记 `NOT_RUN` 或 `UNAVAILABLE`。
