# RailVisionLab 承接说明

## 当前仓库

- **代码基座**：[`yiqi-7/QuickOpenCV`](https://github.com/yiqi-7/QuickOpenCV)
- **基线分支**：`main`
- **承接分支**：`feature/railvisionlab-learning`
- **基线提交**：`a2671d83766f4b0c3ebcb5cbbd4618d6a05a7a`
- **本地目录**：`F:\Notes\RailVisionLab`
- **远程名**：本地 Git 配置中的 `upstream`

本分支用于在 QuickOpenCV 的 C++/OpenCV 入门练习上继续建设钢轨 RGB-D 机器视觉与检测学习仓库。原仓库中的 `src/`、`assets/`、`docs/` 和 CMake 配置均从 `main` 原样保留。

## 学习入口

完整的 25 天课程和建仓规范位于：

- [`docs/机器视觉与检测_25天实战与学习仓库指南.md`](docs/机器视觉与检测_25天实战与学习仓库指南.md)

课程要求后续逐步补齐 `RailVisionLab` 的教学入口、D01 至 D25 练习、合成数据、参考实现、独立测试和运行归档。当前这次承接操作只完成仓库分支、代码落点和课程资料接入，尚未声称这些课程实现已经完成。

## 继续承接

在 `F:\Notes\RailVisionLab` 中执行：

```powershell
git switch feature/railvisionlab-learning
git status --short --branch
Get-Content .\RAILVISIONLAB_HANDOFF.md
Get-Content .\docs\机器视觉与检测_25天实战与学习仓库指南.md -TotalCount 120
```

先从现有 QuickOpenCV 练习确认 C++/OpenCV 环境，再按指南实施规范建设课程入口。现有快速入门代码的编译方式仍以 [`README.md`](README.md) 为准。

## 远程更新

本分支应推送到 QuickOpenCV 远程仓库的同名分支：

```powershell
git push -u upstream feature/railvisionlab-learning
```

后续承接者先运行 `git pull --ff-only`，确认当前分支和工作区状态，再开始修改。不要把私人数据、模型权重、运行输出、虚拟环境或本机配置提交到仓库。

## 已知边界

- `lab.py doctor/prepare/start/check/run` 以及 D01 至 D25 的新目录结构尚未在本次操作中实现。
- 真实相机、真实 RGB-D 数据、DCPNet 权重和工业设备结论不在本分支的已验证范围内。
- 课程中的合成数据和参考实现需要后续承接者按指南逐课实现并记录实际测试结果。
