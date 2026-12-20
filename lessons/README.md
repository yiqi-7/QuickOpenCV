# 25 课目录

每个 `dNN/` 都包含：

- `README.md`：中文教学步骤、六段时间安排、验收和口述题；
- `lesson.yaml`：机器可读的主文件、TODO、夹具、命令和参考边界；
- `starter/`：学生起始骨架；
- `hints/1.md` 至 `3.md`：逐级提示；
- `tests/`：独立构造和验收说明；
- `reference/`：显式 `--ref` 才使用的隔离说明。

课程上游只作为概念衔接。每课都能用本课 fixture 独立启动，参考检查由 `tools/lesson_reference.py` 执行，不调用学生文件。
