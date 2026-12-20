#!/usr/bin/env python3
"""生成 RailVisionLab 的 25 课目录与机器可读元数据。

脚本只创建不存在的文件，不覆盖 work/ 中学习者已经编辑的内容。
课程规则来自 docs/机器视觉与检测_25天实战与学习仓库指南.md。
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LESSONS = ROOT / "lessons"
WORK = ROOT / "work"

REFERENCE_BOUNDARY = (
    "reference/ 仅由显式 --ref 构建和运行，产物写入 runs/.../ref；不覆盖 student/work/notes/params，"
    "starter 中的 TODO 不调用 reference，参考通过不改变学生进度；演示、仿真、教学模型和回放数字必须标注 DEMO/FIXTURE/TEACHING/REPLAY。"
)

COMMON_COMMANDS = [
    "python lab.py start {day}",
    "python lab.py run {day}",
    "python lab.py check {day}",
    "python lab.py hint {day} 1",
    "python lab.py hint {day} 2",
    "python lab.py hint {day} 3",
    "python lab.py run {day} --ref",
    "python lab.py check {day} --ref",
]

LESSONS_DATA = [
    (1, "从一张图到一批图", "C++17", "task.cpp", ["loadFrame", "makePreview", "runBatch"], "把单张图读取扩展为可追溯的批处理", "imread 后先检查 empty，ROI 是共享视图，坏图要记录后继续", "一张图片损坏时，直接跳过它，报表里会少掉什么？", "21 行结果且 20 成功/1 READ_ERROR+REVIEW；坏图不影响后续；路径以清单为基准"),
    (2, "看清光照、噪声和滤波分别改变了什么", "C++17", "task.cpp", ["summarizeGray", "compareFilters"], "比较光照、噪声和滤波对细划痕的影响", "中值滤波按邻域排序，5x5 中 20 个背景值会压过 5 个细线值", "对一条只有 1 像素宽的黑线做 5x5 中值滤波，线会更清楚还是消失？", "统计和剖面可复核；5x5 toy median 为 200"),
    (3, "比较全局阈值与黑帽变换", "C++17", "task.cpp", ["segmentDark", "blackhatResponse"], "比较全局阈值和黑帽响应", "blackhat = closing - image，暗缺陷变成高响应", "轨面左暗右亮时，一个灰度阈值会把哪一侧的正常背景也圈出来？", "toy 序列中心黑帽为 70，严格大于 70 不选中"),
    (4, "把一片白色像素变成可追溯的判断", "C++17", "task.cpp", ["cleanMask", "measureComponents", "decide"], "把二值掩膜转成连通域和图像级判断", "标签 0 是背景；面积阈值相等时用 >= 判 NG；错误状态优先 REVIEW", "两块只在角上接触的白色区域，在四连通和八连通下分别有几个目标？", "四连通 2 块/八连通 1 块；空前景面积 0；坐标加回 ROI 偏移"),
    (5, "沿着中间结果找到最早的错误", "C++17", "task.cpp", ["runInspection", "traceFailure"], "串联传统检测并定位最早异常阶段", "先看中间结果的尺寸、类型和状态，再判断末端结果", "一张漏检图最终掩膜全黑，能直接断定分割阈值过高吗？", "相同参数两次按 ID 一致；至少保存一条失败追踪"),
    (6, "准备棋盘格，建立正确的点对应关系", "Python 3", "task.py", ["board_points", "detect_corners", "audit_views"], "建立棋盘格物点和图像点对应", "10x7 方格对应 9x6 内角点，物点按列 X、行 Y 生成", "横向 10 个格子、纵向 7 个格子，OpenCV 要填的内角点数量是多少？", "54 个内角点；20 mm 时最后一点为 (160,100,0)"),
    (7, "估计内参、畸变和逐图误差", "C++17", "task.cpp", ["fitCamera", "viewRmse", "saveCalibration"], "拟合内参并理解重投影误差", "imageSize 是图像宽高，不是棋盘规格；总体 RMS 要汇总全部点", "一张图的角点误差特别大，总体均方根误差一定很大吗？", "误差向量 (3,4),(0,0) 的 RMS 为 sqrt(25/2)；camera.yml 可回读"),
    (8, "用预留照片求外参，验证坐标方向", "C++17", "task.cpp", ["estimatePose", "invertPose", "projectAxes"], "用 PnP 求位姿并验证正逆方向", "solvePnP 给出板到相机的变换 p_cam=R p_board+t", "solvePnP 输出的平移向量代表相机在板坐标系的位置，还是板原点在相机坐标系的位置？", "指定 K 下投影为 (370,340)；正逆变换往返一致"),
    (9, "自己造一套有真值的眼在手上数据", "Python 3", "task.py", ["make_transform", "inverse_se3", "simulate_pairs"], "用真值生成手眼标定数据", "统一列向量，T_A_B 把 B 点变到 A，C=inverse(G@X)@B", "相机刚性固定在末端，标定板固定在桌面，机械臂运动时哪两个变换不变？", "18 组闭合关系；14 拟合/4 验证且 ID 不交叉"),
    (10, "求手眼矩阵，再故意破坏配对", "C++17", "task.cpp", ["solveEyeInHand", "poseError"], "比较正确配对、噪声和错配", "calibrateHandEye 返回 cam2gripper，即 X；旋转误差要 clamp acos", "图像和机械臂位姿都测得很准，但时间错了一帧，求解器一定会主动报错吗？", "正确教学数据接近真值；错配/退化有诊断"),
    (11, "生成一组有正确位置答案的图", "Python 3", "task.py", ["make_cases", "transform_roi", "mask_iou"], "生成带几何真值的定位扰动", "图像和掩膜的几何变换共享矩阵，掩膜使用最近邻", "图片旋转后，仍拿原来的轴对齐矩形当真值，哪个指标先受到影响？", "18 个案例可追溯；平移点变为 (32,24)；矩形 IoU=1/3"),
    (12, "做固定 ROI、边界和模板三条基线", "C++17", "task.cpp", ["locateEdges", "locateTemplate"], "比较固定、边界和模板定位", "模板峰是匹配窗口左上角，要扣除模板在参考图中的偏移", "同一个工件只有平移时，哪种方法最简单？工件旋转后，单一模板会怎样？", "纯平移 ROI 恢复正确；常量或过大模板明确失败"),
    (13, "比较 ORB 和 SIFT，学会读匹配连线", "C++17", "task.cpp", ["extractFeatures", "filterKnn"], "理解描述子类型、距离和比值测试", "ORB 用 Hamming，SIFT 用 L2；近邻不足和 d2=0 要安全处理", "匹配越多，位姿就越可靠吗？", "18/30 保留，24/30 拒绝；空描述子不崩溃"),
    (14, "用 RANSAC 验证配准，拒绝不可信位置", "C++17", "task.cpp", ["estimateHomography", "validateRoi"], "用单应性和几何检查拒绝不可信定位", "先确认 src 到 dst 方向，再检查内点覆盖和 ROI 合法性", "四个匹配点全在一条线上，能否稳定确定整个平面的投影？", "已知平移方向正确；点不足/共线/空 H 进入 REVIEW"),
    (15, "确定定位方案，准备分割模型输出", "C++17", "task.cpp", ["chooseRoi", "inspectWithRoi"], "选择定位器并接入分数图", "失败样本仍在分母中；分数图保留浮点和来源元数据", "如果相机和钢轨位置已经非常稳定，增加特征配准会引入什么新故障？", "坏 ROI REVIEW；DEMO_SCORE 与真实来源可区分"),
    (16, "先审计样本，再比较两条路线", "Python 3", "task.py", ["audit_manifest", "check_groups", "align_ids"], "审计清单、分组和 RGB-D 配对", "按 ID join，不依赖两个目录排序；重复、漏配、跨组和 UNKNOWN 都要报告", "两张相邻帧分别进入调参组和留出组，结果可能过于乐观的原因是什么？", "五类异常都有明确诊断；无独立留出集写 NO_INDEPENDENT_HOLDOUT"),
    (17, "统一两条路线的图像级判定", "C++17", "task.cpp", ["restoreScore", "binarizeScore", "evaluateImage"], "把传统响应和模型分数映射到同一图像级判定", "先恢复尺寸和激活含义，再用最大连通域规则；错误状态优先", "一个孤立像素置信度 0.99，是否足以整图判 NG？", "面积 7/8、T=10 按最大块判 OK；坏状态 REVIEW"),
    (18, "用 15 张玩具样本学会选择阈值", "Python 3", "task.py", ["count_confusion", "sweep_area", "pick_threshold"], "从四格表和约束选择面积阈值", "NG 是正类；漏检分母是所有真实 NG，过杀分母是所有真实 OK", "面积门槛从 6 提高到 9，漏检和过杀各朝什么方向变？", "T=2/6/9/12 表格正确；漏检上限 20% 选择 T=6"),
    (19, "验证 Python 与 C++ 是否算出同一个结果", "C++17 + Python", "task.cpp", ["loadTensor", "compareTensor", "runOrt (optional)"], "逐阶段比较张量和回放结果", "先检查字节数、形状、布局和 dtype，再比较数值", "Python 和 C++ 的叠加图看起来一样，能说明输入张量和模型输出完全一致吗？", "相同 f32 字节精确一致；故意布局错误可检测；真实模型未跑写 NOT_RUN"),
    (20, "锁定方案后复测，写清计时范围", "Python 3", "task.py", ["validate_lock", "summarize_latency", "make_report"], "锁定配置并统计延迟边界", "P95 使用最近秩；预热不计入准确性样本；阶段 P95 不相加", "只测模型的一部分得到的 FPS，能否直接用来推算整套设备每秒检查多少件？", "1..10 ms 的最近秩 P95 为 10；空数组为 N/A"),
    (21, "画出触发、曝光、传输与收帧的时间线", "Python 3", "task.py", ["make_events", "compare_clocks"], "区分曝光时间与到达时间", "网络延迟可以改变到达差但不改变曝光差；不同 clock_id 不能直接相减", "两张图在主机上恰好同时收到，它们是否一定同时曝光？", "两种相反案例可构造；异时基明确标记"),
    (22, "写一个不会因丢一帧而连续错配的程序", "C++17", "task.cpp", ["pushFrame", "matchPending", "flushExpired"], "在丢帧、乱序和超时下保持一对一配对", "共同 trigger_id 优先；否则在有限窗口找最近且未使用的帧", "A 路 4 张、B 路 3 张，按到达顺序两两取出，哪一对最先出错？", "配成 (0,1),(40,41),(120,121)，A80 未配对，P95=1ms"),
    (23, "选一个方向深入，三维测量或部署排错", "Python 3 / C++17", "task.py", ["backproject", "plane_residual"], "默认练三维反投影，也可切换部署排错", "深度单位、Z 定义、平面法向和阶段容差必须写入记录", "16 位深度图为什么不天然等于毫米深度？", "三维平面残差接近 0，凹陷绝对值接近 2mm；部署错误可定位"),
    (24, "完成一次可以复现的两分钟演示", "C++17", "task.cpp", ["inspectOne", "dispatchResult"], "把读图、定位、判定和日志串成演示", "任何坏图或定位失败都不能显示绿色 OK；每条结果可追溯", "如果只拿到仓库，最先会卡在数据路径、编译、依赖还是模型权重？", "从另一 cwd 可复跑；坏图不放行；结果含状态、原因和耗时"),
    (25, "用实验证据回答三个面试问题", "Markdown", "task.md", ["填写证据表", "完成限时口述", "写项目讲述与局限"], "用证据讲清标定、指标和同步", "把实测、模拟、回放和未验证分开；口述质量保持 MANUAL", "项目中你亲自实现、使用仓库提供、仅设计但未验证的部分各有哪些？", "结构和证据路径可检查；未验证数字标 NOT_RUN；口述不自动满分"),
]


def write_if_missing(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text(text, encoding="utf-8")


def yaml_quote(value: str) -> str:
    return '"' + value.replace('"', '\\"') + '"'


def starter_text(day: int, language: str, main_name: str, todos: list[str]) -> str:
    todo_lines = "\n".join(f"// TODO(D{day:02d}): implement {item}" for item in todos)
    if language.startswith("Python"):
        todo_lines = "\n".join(f"# TODO(D{day:02d}): implement {item}" for item in todos)
        return (
            f'"""D{day:02d} 学生练习骨架。先阅读 lessons/d{day:02d}/README.md，再逐个删除 TODO。"""\n\n'
            "from pathlib import Path\n\n"
            f"DAY = {day}\n\n"
            + "\n".join(f"def {item.replace(' ', '_').replace('(optional)', '_optional')}(*args, **kwargs):\n    {todo!r}\n    raise NotImplementedError({todo!r})\n" for item, todo in [(x, f'TODO: {x}') for x in todos])
            + "\n\nif __name__ == '__main__':\n    print(f'D{DAY:02d} starter: complete TODOs in this file')\n"
        )
    if language == "Markdown":
        return (
            f"# D{day:02d} 证据练习\n\n"
            "## TODO\n\n"
            + "\n".join(f"- [ ] {item}" for item in todos)
            + "\n\n## 证据表\n\n| 问题 | 证据路径 | 来源分类 | 实际数字 | 限制 |\n|---|---|---|---|---|\n| 手眼标定 | 待填 | NOT_RUN | 待填 | 待填 |\n| 漏检与过杀 | 待填 | NOT_RUN | 待填 | 待填 |\n| 多相机同步 | 待填 | NOT_RUN | 待填 | 待填 |\n\n## 口述记录\n\n- 90 秒手眼标定：\n- 90 秒漏检与过杀：\n- 90 秒多相机同步：\n"
        )
    return (
        f"// D{day:02d} 学生练习骨架：{main_name}\n"
        "#include <iostream>\n#include <stdexcept>\n#include <string>\n\n"
        + todo_lines
        + "\n\nint main() {\n    std::cout << \"D"
        + f"{day:02d} starter: complete TODOs in this file\\n\";\n"
        + "    return 0;\n}\n"
    )


def reference_text(day: int, language: str, title: str, acceptance: str) -> str:
    if language.startswith("Python"):
        return (
            f'"""D{day:02d} 隔离参考说明：{title}。\n'
            "参考检查由 tools/lesson_reference.py 的独立夹具执行；本文件只用于阅读。\n"
            f"验收摘要：{acceptance}\n\"\"\"\n\n"
            "if __name__ == '__main__':\n    print('请使用 python lab.py run " + f'{day:02d}' + " --ref')\n"
        )
    if language == "Markdown":
        return f"# D{day:02d} 参考说明\n\n`reference/` 只供显式参考运行。\n\n验收摘要：{acceptance}\n"
    return (
        f"// D{day:02d} 隔离参考说明：{title}\n"
        "// 独立检查由 tools/lesson_reference.py 运行，本文件不调用 work/ 中的 starter。\n"
        f"// 验收摘要：{acceptance}\n\n"
        "#include <iostream>\n\nint main() {\n    std::cout << \"Reference fixture only\\n\";\n    return 0;\n}\n"
    )


def lesson_readme(item: dict[str, object]) -> str:
    day = int(item["day"])
    day_s = f"{day:02d}"
    title = str(item["title"])
    main_file = str(item["main_file"])
    todos = item["todos"]
    return f"""# D{day_s}　{title}

**今天解决的问题**：{item['problem']}。

**一个原理**：{item['principle']}。

**开始前先猜**：{item['guess']}

## 课程边界

- 可独立启动：是。前置只要求基础环境和本课固定夹具，不把上游课程当作硬依赖。
- 主要编辑文件：`work/d{day_s}/{Path(main_file).name}`
- 主要 TODO：{', '.join(todos)}
- 参考边界：{REFERENCE_BOUNDARY}

## 120 分钟动作

1. **00–15 分钟**：运行 `python lab.py start {day_s}`，阅读本页、`work/d{day_s}/notes.md` 和参数文件，写下预测。
2. **15–35 分钟**：打开主文件，找到 TODO，先用本课 `tests/` 中的固定夹具手算一个最小例子。
3. **35–55 分钟**：只实现第一个 TODO，运行 `python lab.py run {day_s}`，记录输出目录和第一个差异。
4. **55–80 分钟**：实现其余 TODO，遇到阻塞按 `python lab.py hint {day_s} 1`、`2`、`3` 逐级查看。
5. **80–105 分钟**：运行 `python lab.py check {day_s}`，将失败样本、数值和中间产物写进 notes.md。
6. **105–120 分钟**：运行 `python lab.py run {day_s} --ref` 与 `python lab.py check {day_s} --ref`，只比较解释和独立夹具，不复制参考代码。

## 命令清单

```powershell
python lab.py start {day_s}
python lab.py run {day_s}
python lab.py check {day_s}
python lab.py hint {day_s} 1
python lab.py hint {day_s} 2
python lab.py hint {day_s} 3
python lab.py run {day_s} --ref
python lab.py check {day_s} --ref
```

## 本课验收

{item['acceptance']}

## 口述题

{item['guess']}

## 不看答案重写的小任务

用新的坐标、尺寸或顺序再构造一个同类夹具，并把输入、预期、实际和差异写入 `work/d{day_s}/notes.md`。参考路径通过不改变学生进度。
"""


def yaml_text(item: dict[str, object]) -> str:
    day = int(item["day"])
    day_s = f"{day:02d}"
    commands = [command.format(day=day_s) for command in COMMON_COMMANDS]
    if day == 1:
        commands.append("python lab.py run 01 --all-dev")
    if day == 23:
        commands.extend(["python lab.py run 23 --track deploy", "python lab.py check 23 --track deploy"])
    lines = [
        f"id: D{day_s}",
        f"title: {yaml_quote(str(item['title']))}",
        f"language: {yaml_quote(str(item['language']))}",
        f"main_file: {yaml_quote(str(item['main_file']))}",
        "todo:",
        *[f"  - {yaml_quote(str(value))}" for value in item["todos"]],
        "prerequisites:",
        "  - 基础环境",
        "  - 本课固定 fixture，可独立生成",
        "conceptual_context: " + yaml_quote("上游课程只作概念衔接，不是启动依赖"),
        "independent_start: true",
        "commands:",
        *[f"  - {yaml_quote(command)}" for command in commands],
        "acceptance: " + yaml_quote(str(item["acceptance"])),
        "fixture_paths:",
        f"  - {yaml_quote(f'lessons/d{day_s}/tests/fixtures/')}",
        "outputs:",
        f"  - {yaml_quote(f'runs/demo/d{day_s}/student/<run_id>/run.json')}",
        "manual_checks:",
        "  - " + yaml_quote("阅读中间图和 notes.md，确认实际观察与预测分开"),
        "reference_boundary: " + yaml_quote(REFERENCE_BOUNDARY),
    ]
    return "\n".join(lines) + "\n"


def main() -> None:
    manifest: list[dict[str, object]] = []
    for day, title, language, file_name, todos, problem, principle, guess, acceptance in LESSONS_DATA:
        main_file = f"work/d{day:02d}/{file_name}"
        item: dict[str, object] = {
            "day": day,
            "id": f"D{day:02d}",
            "title": title,
            "language": language,
            "main_file": main_file,
            "todos": todos,
            "problem": problem,
            "principle": principle,
            "guess": guess,
            "acceptance": acceptance,
            "independent_start": True,
            "reference_boundary": REFERENCE_BOUNDARY,
        }
        manifest.append(item)
        lesson_dir = LESSONS / f"d{day:02d}"
        starter_dir = lesson_dir / "starter"
        reference_dir = lesson_dir / "reference"
        tests_dir = lesson_dir / "tests" / "fixtures"
        hints_dir = lesson_dir / "hints"
        for directory in (starter_dir, reference_dir, tests_dir, hints_dir, WORK / f"d{day:02d}"):
            directory.mkdir(parents=True, exist_ok=True)
        write_if_missing(lesson_dir / "README.md", lesson_readme(item))
        write_if_missing(lesson_dir / "lesson.yaml", yaml_text(item))
        write_if_missing(starter_dir / file_name, starter_text(day, language, file_name, todos))
        if day == 23:
            write_if_missing(starter_dir / "deploy.cpp", starter_text(day, "C++17", "deploy.cpp", ["compareStages"]))
        write_if_missing(reference_dir / file_name, reference_text(day, language, title, acceptance))
        write_if_missing(reference_dir / "README.md", f"# D{day:02d} 参考实现\n\n显式运行 `python lab.py run {day:02d} --ref` 才会生成参考产物。\n\n{REFERENCE_BOUNDARY}\n")
        write_if_missing(tests_dir / "fixture.json", json.dumps({"day": f"D{day:02d}", "acceptance": acceptance, "independent": True}, ensure_ascii=False, indent=2) + "\n")
        write_if_missing(lesson_dir / "tests" / "test_spec.md", f"# D{day:02d} 独立夹具\n\n{acceptance}\n\n测试必须用独立构造、手算值或几何不变量，不能只比较 starter 与 reference 的文本。\n")
        for level, text in enumerate(
            [
                f"先把问题拆成输入、输出和状态。D{day:02d} 的第一个 TODO 是 `{todos[0]}`。不要先打开参考代码。",
                f"检查 `lessons/d{day:02d}/tests/fixtures/fixture.json`，先用固定输入写一个手算或不变量断言，再选择 OpenCV/Python API。",
                f"伪代码：读取固定夹具 → 校验尺寸/类型/状态 → 完成 `{todos[0]}` → 保存中间结果 → 用独立值比较 → 在 notes.md 记录差异。",
            ],
            1,
        ):
            write_if_missing(hints_dir / f"{level}.md", text + "\n")
    (ROOT / "course_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"generated {len(manifest)} lessons under {LESSONS}")


if __name__ == "__main__":
    main()
