# 完整课程示例

`tools/full_course.py` 是 25 课的完整离线教学运行器。每一课的算法实现、固定输入、输出摘要和结果文件都由它直接生成到 `runs/full_course/dNN/`。

本目录用于放置按课拆分的完整示例代码。若某课尚未拆成单独的 `.py`/`.cpp` 文件，直接运行完整课程入口即可获得该课的完整结果：

```powershell
python lab.py complete 01
python lab.py complete --all
```

课程说明和公式见 `lessons/dNN/README.md`。结果中的数字必须按 `DEMO`、`FIXTURE`、`TEACHING` 或 `REPLAY` 理解，不能当作真实 DCPNet 或现场指标。
