# work/ 自主学习代码区

这里是你真正要编辑的代码目录。每课先打开 `lessons/dNN/README.md`，然后在文件树中打开对应的 `work/dNN/task.cpp` 或 `work/dNN/task.py`。

- 不要先打开 `lessons/dNN/solution/`；那是完成后的参考。
- 每次只改一个小函数，运行一次，观察编译器和输出。
- `notes.md` 记录你的预测、实际观察、最早差异和下一步。
- `params.json` 是本课可以调整的教学参数。

C++ 课在仓库根目录运行：

```powershell
.\build.ps1 -Lesson NN -LessonRun
```

Python 课直接运行：

```powershell
py -3 work\dNN\task.py
```

完成一个阶段后，提交 `work/dNN/` 和对应的 `notes.md` 到阶段分支。不要提交 `runs/`、真实数据、模型权重或本机配置。
