#!/usr/bin/env python3
"""RailVisionLab 的统一学习入口。

这个入口把课程启动、合成数据、参考夹具、学习状态和阶段 Git 分支放在一起。
学生代码仍然保留在 work/dNN/，参考路径单独写入 runs/，不会覆盖练习文件。
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import math
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parent
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
LESSONS = ROOT / "lessons"
WORK = ROOT / "work"
RUNS = ROOT / "runs"
DATA = ROOT / "data"
DEMO = DATA / "demo"
CONFIGS = ROOT / "configs"
REPORTS = ROOT / "reports"
TOOLS = ROOT / "tools"
STATE = REPORTS / "progress.json"

STAGES = {
    1: {"name": "foundation", "title": "传统检测", "days": (1, 5)},
    2: {"name": "calibration", "title": "标定与坐标", "days": (6, 10)},
    3: {"name": "localization", "title": "轨面定位", "days": (11, 15)},
    4: {"name": "decision", "title": "判定与部署", "days": (16, 20)},
    5: {"name": "delivery", "title": "同步与交付", "days": (21, 25)},
}


def load_catalog() -> list[dict[str, Any]]:
    path = ROOT / "course_manifest.json"
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def lesson(day: int) -> dict[str, Any]:
    for item in load_catalog():
        if int(item["day"]) == day:
            return item
    raise SystemExit(f"找不到 D{day:02d} 课程元数据，请先运行 py -3 tools/generate_course.py")


def day_text(value: str | int) -> str:
    return f"D{int(value):02d}"


def print_header(title: str) -> None:
    print(f"\n=== {title} ===")


def json_dump(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def update_progress(day: int, field: str, value: Any) -> None:
    state = read_json(STATE, {"lessons": {}})
    state.setdefault("lessons", {}).setdefault(day_text(day), {})[field] = value
    state["updated_at"] = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    json_dump(STATE, state)


def import_cv2_numpy():
    try:
        import cv2  # type: ignore
        import numpy as np  # type: ignore
    except Exception as exc:  # pragma: no cover - depends on local environment
        raise RuntimeError(
            "D01 demo 需要 Python OpenCV 和 NumPy。请执行：py -3 -m pip install -r requirements-core.txt"
        ) from exc
    return cv2, np


def make_demo_image(index: int, label: str, group: int, cv2: Any, np: Any):
    height, width = 480, 640
    yy, xx = np.mgrid[0:height, 0:width]
    base = 125 + 18 * (xx / width) + 8 * np.sin(yy / 47.0)
    rng = np.random.default_rng(314 + index + group * 100)
    image = np.clip(base + rng.normal(0, 3.0, (height, width)), 0, 255).astype(np.uint8)
    image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    rail = (100, 40, 440, 400)
    x, y, w, h = rail
    cv2.rectangle(image, (x, y), (x + w - 1, y + h - 1), (145, 145, 145), -1)
    for offset in range(0, w, 44):
        cv2.line(image, (x + offset, y), (x + offset + 26, y + h - 1), (136, 136, 136), 1)
    cv2.line(image, (x, y + 22), (x + w - 1, y + 22), (205, 205, 205), 3)
    cv2.line(image, (x, y + h - 24), (x + w - 1, y + h - 24), (80, 80, 80), 3)
    mask = np.zeros((height, width), dtype=np.uint8)
    if label == "NG":
        if index % 2 == 0:
            pts = np.array([[x + 80, y + 120], [x + 350, y + 235]], dtype=np.int32)
            cv2.line(image, tuple(pts[0]), tuple(pts[1]), (42, 42, 42), 5)
            cv2.line(mask, tuple(pts[0]), tuple(pts[1]), 255, 5)
        else:
            center = (x + 290, y + 265)
            cv2.circle(image, center, 18, (225, 225, 225), -1)
            cv2.circle(mask, center, 18, 255, -1)
    depth = np.full((height, width), 1000, dtype=np.uint16)
    depth = np.clip(depth + ((xx - width / 2) / 8).astype(np.int16), 0, 65535).astype(np.uint16)
    return image, depth, mask


def prepare_demo() -> int:
    cv2, np = import_cv2_numpy()
    for sub in ("rgb", "depth", "mask"):
        (DEMO / sub).mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, str]] = []
    for group in range(1, 7):
        split = "dev" if group <= 4 else "holdout"
        for index in range(1, 6):
            sample_id = f"g{group:02d}_{index:03d}"
            label = "NG" if index in (2, 4) else "OK"
            image, depth, mask = make_demo_image(index, label, group, cv2, np)
            cv2.imwrite(str(DEMO / "rgb" / f"{sample_id}.png"), image)
            cv2.imwrite(str(DEMO / "depth" / f"{sample_id}.png"), depth)
            cv2.imwrite(str(DEMO / "mask" / f"{sample_id}.png"), mask)
            rows.append(
                {
                    "id": sample_id,
                    "group_id": f"g{group:02d}",
                    "source": "demo",
                    "split": split,
                    "rgb": f"rgb/{sample_id}.png",
                    "depth": f"depth/{sample_id}.png",
                    "mask": f"mask/{sample_id}.png",
                    "true_label": label,
                }
            )
    manifest = DEMO / "manifest.csv"
    with manifest.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    with (DEMO / "faults.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["id", "rgb", "expected_status", "expected_label"])
        writer.writeheader()
        writer.writerow(
            {
                "id": "fault_missing_001",
                "rgb": "rgb/does-not-exist.png",
                "expected_status": "READ_ERROR",
                "expected_label": "REVIEW",
            }
        )
    json_dump(
        DEMO / "generation.json",
        {
            "seed": 314,
            "size": [640, 480],
            "dev_count": 20,
            "holdout_count": 10,
            "fault_count": 1,
            "roi": [100, 40, 440, 400],
            "generated_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        },
    )
    print(f"已生成 demo 数据：{manifest}")
    print("开发集 20 张，留出集 10 张，独立故障样本 1 条，随机种子 314。")
    return 0


def read_manifest(split: str | None = None) -> list[dict[str, str]]:
    manifest = DEMO / "manifest.csv"
    if not manifest.exists():
        raise RuntimeError("没有 demo 清单，请先运行：py -3 lab.py prepare")
    with manifest.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    return [row for row in rows if split is None or row.get("split") == split]


def make_run_dir(day: int, mode: str, data_name: str) -> Path:
    run_id = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    path = RUNS / data_name / f"d{day:02d}" / mode / run_id
    path.mkdir(parents=True, exist_ok=True)
    return path


def copy_latest(run_dir: Path, data_name: str, day: int, mode: str) -> None:
    latest = RUNS / data_name / f"d{day:02d}" / mode / "latest"
    if latest.exists():
        shutil.rmtree(latest)
    shutil.copytree(run_dir, latest)


def run_d01_reference(run_dir: Path, all_dev: bool = True) -> dict[str, Any]:
    cv2, np = import_cv2_numpy()
    rows = read_manifest("dev")
    if not all_dev:
        rows = rows[:1]
    roi_x, roi_y, roi_w, roi_h = 100, 40, 440, 400
    output_dir = run_dir / "images"
    output_dir.mkdir(parents=True, exist_ok=True)
    predictions: list[dict[str, Any]] = []
    for row in rows:
        sample_id = row["id"]
        raw_path = DEMO / row["rgb"]
        image = cv2.imread(str(raw_path), cv2.IMREAD_COLOR)
        if image is None or image.size == 0:
            predictions.append(
                {
                    "id": sample_id,
                    "source": "demo",
                    "method": "classic_preview",
                    "true_label": row["true_label"],
                    "status": "READ_ERROR",
                    "reason": "RGB_READ_ERROR",
                    "max_area_px": "N/A",
                    "threshold_px": 0,
                    "pred": "REVIEW",
                    "time_ms": "N/A",
                }
            )
            continue
        start = time.perf_counter()
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        roi = image[roi_y : roi_y + roi_h, roi_x : roi_x + roi_w]
        roi_gray = gray[roi_y : roi_y + roi_h, roi_x : roi_x + roi_w]
        _, mask = cv2.threshold(roi_gray, 100, 255, cv2.THRESH_BINARY_INV)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        overlay = image.copy()
        color = np.zeros_like(roi)
        color[:, :, 2] = mask
        overlay[roi_y : roi_y + roi_h, roi_x : roi_x + roi_w] = cv2.addWeighted(roi, 0.72, color, 0.28, 0)
        cv2.rectangle(overlay, (roi_x, roi_y), (roi_x + roi_w, roi_y + roi_h), (0, 255, 255), 2)
        count, _, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
        max_area = int(max(stats[1:, cv2.CC_STAT_AREA])) if count > 1 else 0
        elapsed = (time.perf_counter() - start) * 1000.0
        cv2.imwrite(str(output_dir / f"{sample_id}_raw.png"), image)
        cv2.imwrite(str(output_dir / f"{sample_id}_gray.png"), gray)
        cv2.imwrite(str(output_dir / f"{sample_id}_mask.png"), mask)
        cv2.imwrite(str(output_dir / f"{sample_id}_overlay.png"), overlay)
        predictions.append(
            {
                "id": sample_id,
                "source": "demo",
                "method": "classic_preview",
                "true_label": row["true_label"],
                "status": "SUCCESS",
                "reason": "PREVIEW_ONLY",
                "max_area_px": max_area,
                "threshold_px": 0,
                "pred": "PENDING",
                "time_ms": round(elapsed, 3),
            }
        )
    fault_file = DEMO / "faults.csv"
    with fault_file.open("r", encoding="utf-8", newline="") as handle:
        fault = next(csv.DictReader(handle))
    predictions.append(
        {
            "id": fault["id"],
            "source": "demo",
            "method": "classic_preview",
            "true_label": "UNKNOWN",
            "status": fault["expected_status"],
            "reason": "FAULT_FIXTURE",
            "max_area_px": "N/A",
            "threshold_px": 0,
            "pred": fault["expected_label"],
            "time_ms": "N/A",
        }
    )
    with (run_dir / "batch.csv").open("w", encoding="utf-8", newline="") as handle:
        fields = [
            "id",
            "source",
            "method",
            "true_label",
            "status",
            "reason",
            "max_area_px",
            "threshold_px",
            "pred",
            "time_ms",
        ]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(predictions)
    summary = {
        "rows": len(predictions),
        "success": sum(row["status"] == "SUCCESS" for row in predictions),
        "read_error": sum(row["status"] == "READ_ERROR" for row in predictions),
        "preview_only": True,
    }
    json_dump(run_dir / "summary.json", summary)
    return summary


def run_reference_fixture(day: int, run_dir: Path, track: str = "vision") -> dict[str, Any]:
    script = TOOLS / "lesson_reference.py"
    command = [sys.executable, str(script), day_text(day), "--track", track]
    completed = subprocess.run(
        command,
        cwd=str(ROOT),
        text=True,
        capture_output=True,
        check=False,
    )
    if completed.stdout:
        (run_dir / "reference.json").write_text(completed.stdout, encoding="utf-8")
    if completed.stderr:
        (run_dir / "stderr.txt").write_text(completed.stderr, encoding="utf-8")
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr or f"参考夹具失败，退出码 {completed.returncode}")
    try:
        return json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError("参考夹具没有输出合法 JSON") from exc


def build_cpp_lesson(day: int, source: Path, run_dir: Path) -> dict[str, Any]:
    """尝试编译当前课的 C++ 学生文件，不把编译结果当作算法验收。"""
    build_dir = ROOT / "build" / f"lesson-d{day:02d}"
    open_cv_dir = os.environ.get("OpenCV_DIR", "E:/opencv/cmake/opencv4")
    configure = subprocess.run(
        [
            "cmake",
            "-S",
            str(ROOT),
            "-B",
            str(build_dir),
            f"-DOpenCV_DIR={open_cv_dir}",
            f"-DLESSON_SOURCE={source}",
        ],
        cwd=str(ROOT),
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=False,
    )
    (run_dir / "cmake_configure.txt").write_text(
        (configure.stdout or "") + (configure.stderr or ""), encoding="utf-8"
    )
    if configure.returncode != 0:
        return {
            "status": "BUILD_UNAVAILABLE",
            "reason": "CMAKE_CONFIGURE_FAILED",
            "exit_code": configure.returncode,
            "next": "在 VS Developer PowerShell 中设置 OpenCV_DIR 后重试",
        }
    build = subprocess.run(
        ["cmake", "--build", str(build_dir), "--config", "Release", "--target", "railvision_lesson", "--parallel", "8"],
        cwd=str(ROOT),
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=False,
    )
    (run_dir / "cmake_build.txt").write_text((build.stdout or "") + (build.stderr or ""), encoding="utf-8")
    if build.returncode != 0:
        return {"status": "COMPILE_FAILED", "reason": "CXX_COMPILE_ERROR", "exit_code": build.returncode}
    executable = build_dir / "Release" / "railvision_lesson.exe"
    if not executable.exists():
        executable = build_dir / "railvision_lesson"
    return {"status": "COMPILED", "executable": str(executable), "exit_code": 0}


def run_student(day: int, run_dir: Path, track: str = "vision") -> dict[str, Any]:
    info = lesson(day)
    file_name = "deploy.cpp" if day == 23 and track == "deploy" else Path(info["main_file"]).name
    source = WORK / f"d{day:02d}" / file_name
    effective_todos = ["compareStages"] if day == 23 and track == "deploy" else info["todos"]
    payload: dict[str, Any] = {
        "day": day_text(day),
        "mode": "student",
        "track": track,
        "status": "PENDING",
        "message": "学生练习保留 TODO。请打开 work/dNN/ 中的主文件，完成后再运行 check。",
        "main_file": f"work/d{day:02d}/{file_name}",
        "todos": effective_todos,
        "fixture_paths": [f"lessons/d{day:02d}/tests/fixtures/"],
    }
    if source.suffix.lower() == ".cpp":
        payload["build"] = build_cpp_lesson(day, source, run_dir)
        if payload["build"].get("status") == "COMPILED":
            executable = Path(payload["build"]["executable"])
            executed = subprocess.run([str(executable)], cwd=str(ROOT), text=True, encoding="utf-8", errors="replace", capture_output=True, check=False)
            (run_dir / "program_stdout.txt").write_text(executed.stdout or "", encoding="utf-8")
            (run_dir / "program_stderr.txt").write_text(executed.stderr or "", encoding="utf-8")
            payload["execution"] = {"status": "RAN" if executed.returncode == 0 else "PROGRAM_FAILED", "exit_code": executed.returncode}
    elif source.suffix.lower() == ".py":
        syntax = subprocess.run([sys.executable, "-m", "py_compile", str(source)], cwd=str(ROOT), text=True, encoding="utf-8", errors="replace", capture_output=True, check=False)
        payload["build"] = {"status": "SYNTAX_OK" if syntax.returncode == 0 else "PYTHON_SYNTAX_ERROR", "exit_code": syntax.returncode}
        if syntax.stderr:
            (run_dir / "python_compile.txt").write_text(syntax.stderr, encoding="utf-8")
        if syntax.returncode == 0:
            executed = subprocess.run([sys.executable, str(source)], cwd=str(ROOT), text=True, encoding="utf-8", errors="replace", capture_output=True, check=False)
            (run_dir / "program_stdout.txt").write_text(executed.stdout or "", encoding="utf-8")
            (run_dir / "program_stderr.txt").write_text(executed.stderr or "", encoding="utf-8")
            payload["execution"] = {"status": "RAN" if executed.returncode == 0 else "PROGRAM_FAILED", "exit_code": executed.returncode}
    else:
        payload["build"] = {"status": "MANUAL", "reason": "文本课程"}
    json_dump(run_dir / "student_status.json", payload)
    (run_dir / "README.md").write_text(
        f"# {day_text(day)} 学生运行记录\n\n当前练习仍有 TODO：{', '.join(effective_todos)}。\n\n主文件：`{payload['main_file']}`\n\n本次构建状态：`{payload['build']['status']}`。构建状态不等于课程验收通过。\n",
        encoding="utf-8",
    )
    return payload


def cmd_doctor(_: argparse.Namespace) -> int:
    print_header("环境体检")
    print(f"仓库：{ROOT}")
    print(f"系统：{platform.platform()}")
    print(f"Python：{sys.executable} ({platform.python_version()})")
    for command in (("cmake", "--version"), ("git", "--version")):
        try:
            result = subprocess.run(command, capture_output=True, text=True, check=False)
            print(f"{command[0]}：{result.stdout.splitlines()[0] if result.stdout else '不可用'}")
        except OSError:
            print(f"{command[0]}：NOT_FOUND")
    try:
        import cv2  # type: ignore
        import numpy as np  # type: ignore
        print(f"Python OpenCV：{cv2.__version__}")
        print(f"NumPy：{np.__version__}")
        print(f"SIFT：{'可用' if hasattr(cv2, 'SIFT') else '不可用'}")
    except Exception as exc:
        print(f"Python OpenCV：UNAVAILABLE ({exc})")
    print(f"课程元数据：{len(load_catalog())}/25")
    print("可选能力：ONNX Runtime、Open3D、真实 DCPNet 模型需要单独安装或配置。")
    return 0


def cmd_prepare(args: argparse.Namespace) -> int:
    if args.data == "demo":
        return prepare_demo()
    config = CONFIGS / "real.local.json"
    if not config.exists():
        print(f"真实数据配置不存在：{config}")
        print("请复制 configs/real.example.json 为 configs/real.local.json，再填入授权路径。不会自动切换到 demo。")
        return 2
    payload = read_json(config, {})
    missing = [key for key in ("data_root", "manifest") if not payload.get(key)]
    if missing:
        print(f"真实数据配置缺少字段：{', '.join(missing)}")
        return 2
    print(f"真实数据配置已读取：{config}")
    print("本命令只做只读检查，后续课程会继续校验 RGB、深度和标签配对。")
    return 0


def cmd_start(args: argparse.Namespace) -> int:
    day = int(args.day)
    info = lesson(day)
    lesson_dir = LESSONS / f"d{day:02d}"
    work_dir = WORK / f"d{day:02d}"
    work_dir.mkdir(parents=True, exist_ok=True)
    starter = lesson_dir / "starter"
    if starter.exists():
        for source in starter.rglob("*"):
            if source.is_file():
                target = work_dir / source.relative_to(starter)
                target.parent.mkdir(parents=True, exist_ok=True)
                if not target.exists():
                    shutil.copy2(source, target)
    params = work_dir / "params.json"
    if not params.exists():
        json_dump(params, {"seed": 314, "data": "demo", "day": day_text(day), "area_threshold_px": 10})
    notes = work_dir / "notes.md"
    if not notes.exists():
        notes.write_text(
            f"# {day_text(day)} 学习记录\n\n"
            f"## 我的预测\n\n{info['guess']}\n\n"
            "## 我今天亲手写了什么\n\n- TODO：\n\n"
            "## 实际观察\n\n- 样本 ID / 数值 / 单位：\n\n"
            "## 最早出现差异的阶段\n\n- 原始数据 / 定位 / 预处理 / 推理 / 后处理 / 统计：\n\n"
            "## 对照实验\n\n- 只修改的一个变量：\n- 结果：\n- 副作用：\n\n"
            "## 明天的第一步\n\n- `python lab.py ...`\n",
            encoding="utf-8",
        )
    update_progress(day, "started_at", dt.datetime.now().astimezone().isoformat(timespec="seconds"))
    print_header(f"{day_text(day)} {info['title']}")
    print(f"今天解决：{info['problem']}")
    print(f"一个原理：{info['principle']}")
    print(f"先猜：{info['guess']}")
    print(f"主要文件：{work_dir / Path(info['main_file']).name}")
    print("TODO：" + "；".join(info["todos"]))
    print(f"课程说明：{lesson_dir / 'README.md'}")
    print("下一步：先打开 notes.md 写下预测，再编辑主文件。")
    print(f"运行：python lab.py run {day:02d}")
    print(f"检查：python lab.py check {day:02d}")
    return 0


def cmd_hint(args: argparse.Namespace) -> int:
    day = int(args.day)
    level = int(args.level)
    if level not in (1, 2, 3):
        print("提示等级只能是 1、2、3")
        return 2
    path = LESSONS / f"d{day:02d}" / "hints" / f"{level}.md"
    if not path.exists():
        print(f"提示文件不存在：{path}")
        return 2
    print(path.read_text(encoding="utf-8"))
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    day = int(args.day)
    mode = "ref" if args.ref else "student"
    data_name = args.data
    if data_name == "demo" and not (DEMO / "manifest.csv").exists():
        prepare_demo()
    if data_name == "real":
        config = CONFIGS / "real.local.json"
        if not config.exists():
            print(f"真实数据配置不存在：{config}")
            return 2
    run_dir = make_run_dir(day, mode, data_name)
    info = lesson(day)
    started = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    if args.ref and day == 1:
        result = run_d01_reference(run_dir, all_dev=args.all_dev)
    elif args.ref:
        result = run_reference_fixture(day, run_dir, track=args.track)
    else:
        result = run_student(day, run_dir, track=args.track)
    archive = {
        "day": day_text(day),
        "mode": mode,
        "data": data_name,
        "backend": "classic_preview" if day == 1 and args.ref else "fixture_reference" if args.ref else "student_pending",
        "track": args.track,
        "seed": 314,
        "config": str(WORK / f"d{day:02d}" / "params.json"),
        "main_file": f"work/d{day:02d}/{('deploy.cpp' if day == 23 and args.track == 'deploy' else Path(info['main_file']).name)}",
        "started_at": started,
        "ended_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "status": "SUCCESS" if args.ref else "PENDING",
        "artifacts": [str(path.relative_to(run_dir)) for path in run_dir.rglob("*") if path.is_file()],
        "result": result,
    }
    json_dump(run_dir / "run.json", archive)
    copy_latest(run_dir, data_name, day, mode)
    update_progress(day, "last_run", {"mode": mode, "path": str(run_dir.relative_to(ROOT)), "status": archive["status"]})
    print_header(f"{day_text(day)} {'参考版' if args.ref else '学生版'}")
    print(f"输出目录：{run_dir}")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if not args.ref:
        print("学生版保留 TODO；完成主文件后重新运行 check。参考版不会覆盖学生文件。")
    return 0


def check_d01_reference() -> tuple[bool, str]:
    temp = ROOT / ".check_tmp_d01"
    if temp.exists():
        shutil.rmtree(temp)
    temp.mkdir(parents=True)
    result = run_d01_reference(temp, all_dev=True)
    shutil.rmtree(temp)
    ok = result.get("rows") == 21 and result.get("success") == 20 and result.get("read_error") == 1
    return ok, f"rows={result.get('rows')} success={result.get('success')} read_error={result.get('read_error')}"


def check_reference(day: int, track: str = "vision") -> tuple[bool, str]:
    if day == 1:
        if not (DEMO / "manifest.csv").exists():
            prepare_demo()
        return check_d01_reference()
    temp = ROOT / ".check_tmp_fixture"
    if temp.exists():
        shutil.rmtree(temp)
    temp.mkdir(parents=True)
    try:
        result = run_reference_fixture(day, temp, track=track)
    finally:
        shutil.rmtree(temp)
    return bool(result.get("ok")), str(result.get("result", result.get("checks", "")))


def check_student(day: int, track: str = "vision") -> tuple[bool, str]:
    info = lesson(day)
    file_name = "deploy.cpp" if day == 23 and track == "deploy" else Path(info["main_file"]).name
    todos = ["compareStages"] if day == 23 and track == "deploy" else info["todos"]
    work_dir = WORK / f"d{day:02d}"
    main = work_dir / file_name
    if not main.exists():
        return False, f"缺少 {main}，先运行 python lab.py start {day:02d}"
    text = main.read_text(encoding="utf-8", errors="replace")
    if "TODO" in text or "NotImplementedError" in text:
        return False, f"仍有 {len(todos)} 个 TODO；可用 python lab.py hint {day:02d} 1"
    return True, "主文件没有发现 TODO，请继续人工核对输出"


def cmd_check(args: argparse.Namespace) -> int:
    days = list(range(1, 26)) if args.all else [int(args.day)]
    if not args.ref:
        days = [int(args.day)] if not args.all else days
    passed = 0
    manual = 0
    for day in days:
        try:
            ok, detail = check_reference(day, track=args.track) if args.ref else check_student(day, track=args.track)
        except Exception as exc:
            ok, detail = False, str(exc)
        status = "PASS" if ok else "FAIL"
        print(f"{day_text(day)} [{status}] {detail}")
        passed += int(ok)
        if not args.ref:
            manual += 1
        update_progress(day, "last_check", {"mode": "ref" if args.ref else "student", "status": status, "detail": detail})
    print(f"汇总：PASS={passed} FAIL={len(days) - passed} MANUAL={manual}")
    return 0 if passed == len(days) else 2


def git_run(arguments: list[str], check: bool = False) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *arguments],
        cwd=str(ROOT),
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=check,
    )


def stage_for(number: int) -> tuple[str, str]:
    if number not in STAGES:
        raise ValueError("阶段只能是 1 到 5")
    item = STAGES[number]
    return f"stage/{number:02d}-{item['name']}", item["title"]


def cmd_stage(args: argparse.Namespace) -> int:
    action = args.action
    if action == "list":
        print("阶段分支建议：")
        for number, item in STAGES.items():
            print(f"  {number}: stage/{number:02d}-{item['name']}  D{item['days'][0]:02d}-D{item['days'][1]:02d} {item['title']}")
        return 0
    if action == "status":
        result = git_run(["status", "--short", "--branch"])
        print(result.stdout, end="")
        if result.stderr:
            print(result.stderr, end="")
        return result.returncode
    if not args.number:
        print("此操作需要阶段编号 1-5")
        return 2
    number = int(args.number)
    branch, title = stage_for(number)
    if action == "create":
        current = git_run(["branch", "--show-current"]).stdout.strip()
        existing = git_run(["show-ref", "--verify", f"refs/heads/{branch}"]).returncode == 0
        result = git_run(["switch", branch] if existing else ["switch", "-c", branch])
        if result.returncode != 0:
            print(result.stderr or result.stdout)
            return result.returncode
        print(f"已切换到 {branch}（{title}），来源分支：{current}")
        print("学习完成后可执行：python lab.py stage commit %d -m \"stage %02d: complete\"" % (number, number))
        print("提交后再执行：python lab.py stage push %d" % number)
        return 0
    if action == "commit":
        message = args.message or f"stage {number:02d}: record {title} learning progress"
        staged = git_run(["add", "-A"])
        if staged.returncode != 0:
            print(staged.stderr)
            return staged.returncode
        diff = git_run(["diff", "--cached", "--quiet"])
        if diff.returncode == 0:
            print("没有可提交的改动。先编辑 work/、notes.md 或课程代码，再重试。")
            return 2
        result = git_run(["commit", "-m", message])
        print(result.stdout or result.stderr, end="")
        return result.returncode
    if action == "push":
        remote_result = git_run(["remote"])
        remotes = remote_result.stdout.split()
        remote = "origin" if "origin" in remotes else "upstream" if "upstream" in remotes else None
        if not remote:
            print("没有找到 origin 或 upstream 远程")
            return 2
        result = git_run(["push", "-u", remote, branch])
        print(result.stdout or result.stderr, end="")
        return result.returncode
    return 2


def run_tool(script_name: str, arguments: list[str]) -> int:
    script = TOOLS / script_name
    if not script.exists():
        print(f"工具尚未生成：{script}")
        return 2
    completed = subprocess.run(
        [sys.executable, str(script), *arguments],
        cwd=str(ROOT),
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    return completed.returncode


def cmd_complete(args: argparse.Namespace) -> int:
    if args.all:
        command = ["--all"]
    elif args.day is not None:
        command = ["--day", f"{int(args.day):02d}"]
    else:
        print("complete 需要课号，或使用 --all")
        return 2
    if args.track:
        command.extend(["--track", args.track])
    return run_tool("full_course.py", command)


def cmd_build(_: argparse.Namespace) -> int:
    return run_tool("build_all.py", ["--all"])


def cmd_status(_: argparse.Namespace) -> int:
    print_header("学习状态")
    state = read_json(STATE, {})
    lessons = state.get("lessons", {})
    for info in load_catalog():
        day = day_text(info["day"])
        item = lessons.get(day, {})
        started = "已启动" if item.get("started_at") else "未启动"
        last = item.get("last_check", {}).get("status", "未检查")
        print(f"{day} {info['title']:<16} {started:<6} check={last}")
    print("\n阶段分支：python lab.py stage list")
    print("下一步：python lab.py start 01")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="RailVisionLab 25 天机器视觉学习入口")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor", help="检查 Python、CMake、Git 和 OpenCV")
    prepare = sub.add_parser("prepare", help="生成 demo 数据或只读检查真实数据")
    prepare.add_argument("--data", choices=("demo", "real"), default="demo")
    start = sub.add_parser("start", help="创建或恢复当天的 work/dNN")
    start.add_argument("day", type=int, choices=range(1, 26))
    hint = sub.add_parser("hint", help="显示分级提示")
    hint.add_argument("day", type=int, choices=range(1, 26))
    hint.add_argument("level", type=int, choices=(1, 2, 3))
    run = sub.add_parser("run", help="运行学生版或独立参考版")
    run.add_argument("day", type=int, choices=range(1, 26))
    run.add_argument("--ref", action="store_true", help="运行参考版，不覆盖学生输出")
    run.add_argument("--data", choices=("demo", "real"), default="demo")
    run.add_argument("--all-dev", action="store_true", help="D01 处理全部开发图")
    run.add_argument("--track", choices=("vision", "3d", "deploy"), default="vision", help="D23 选择 3d 或 deploy 路线")
    check = sub.add_parser("check", help="检查学生结构或参考夹具")
    check.add_argument("day", type=int, nargs="?", choices=range(1, 26))
    check.add_argument("--ref", action="store_true", help="检查独立参考路径")
    check.add_argument("--all", action="store_true", help="检查 D01-D25")
    check.add_argument("--track", choices=("vision", "deploy"), default="vision")
    complete = sub.add_parser("complete", help="运行完整课程示例，不修改 work/ 学生练习")
    complete.add_argument("day", type=int, nargs="?", choices=range(1, 26))
    complete.add_argument("--all", action="store_true", help="运行 D01-D25")
    complete.add_argument("--track", choices=("vision", "3d", "deploy"), default="vision")
    sub.add_parser("build", help="构建 smoke 和可用的完整课程目标")
    status = sub.add_parser("status", help="显示每课进度")
    stage = sub.add_parser("stage", help="管理五个阶段分支")
    stage.add_argument("action", choices=("list", "create", "status", "commit", "push"))
    stage.add_argument("number", nargs="?", type=int, choices=range(1, 6))
    stage.add_argument("-m", "--message")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    handlers = {
        "doctor": cmd_doctor,
        "prepare": cmd_prepare,
        "start": cmd_start,
        "hint": cmd_hint,
        "run": cmd_run,
        "check": cmd_check,
        "status": cmd_status,
        "complete": cmd_complete,
        "build": cmd_build,
        "stage": cmd_stage,
    }
    if args.command == "check" and not args.all and args.day is None:
        print("check 需要课号，或使用 --all")
        return 2
    try:
        return int(handlers[args.command](args))
    except (RuntimeError, ValueError) as exc:
        print(f"错误：{exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
