# RailVisionLab 自主学习入口

这个仓库按 QuickOpenCV 的自主学习方式组织：你自己打开讲义、自己找到 `work/dNN/` 的代码、自己编写、自己编译运行。`solution/` 只在你完成后作为参考，不是默认入口。

学习时不需要先学习 `lab.py`，也不需要先运行统一入口。

## 第一次打开

用 VSCode 打开：

```text
F:\Notes\RailVisionLab
```

然后自己打开：

```text
lessons/d01/README.md
work/d01/task.cpp
work/d01/notes.md
```

先阅读讲义，再编辑 `work/d01/task.cpp`。完成后运行当前课的构建任务，或者在 VSCode 集成终端执行：

```powershell
.\build.ps1 -Lesson 1 -LessonRun
```

你也可以直接在 VSCode 文件树中从 `lessons/d02`、`lessons/d03` 继续找到下一课；不需要使用统一入口任务。

## 每一课的自主流程

1. 打开 `lessons/dNN/README.md`，先读问题、原理、公式和输出解释。
2. 打开 `work/dNN/task.cpp` 或 `work/dNN/task.py`，按照讲义自己编写代码。
3. C++ 课运行 `./build.ps1 -Lesson NN -LessonRun`；Python 课直接运行 `py -3 work\dNN\task.py`。
4. 回到 README 的“结果解读”和“常见错误”，查看 `runs/` 或课程指定输出。
5. 完成后再打开 `lessons/dNN/solution/` 对照完整参考源码。

## 五个阶段

| 阶段 | 课程 | 分支 |
|---|---|---|
| 01 | D01-D05 | `stage/01-foundation` |
| 02 | D06-D10 | `stage/02-calibration` |
| 03 | D11-D15 | `stage/03-localization` |
| 04 | D16-D20 | `stage/04-decision` |
| 05 | D21-D25 | `stage/05-delivery` |

完成一个阶段后，在对应阶段分支提交 `work/dNN/` 代码和 `notes.md`。运行输出、真实数据和模型不提交。

## 结果边界

`solution/` 和 `tools/full_course.py` 的数字来自 DEMO、FIXTURE、REPLAY 或 TEACHING 数据，用来帮助你理解算法和接口。真实相机、真实 RGB-D、DCPNet 权重和工业节拍要在真实环境中另行验证。
