#!/usr/bin/env python3
"""RailVisionLab 一键环境检查与可用课程构建工具。"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
from pathlib import Path
import py_compile
import shutil
import subprocess
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "course_manifest.json"
BUILD_ROOT = ROOT / "build" / "automation"


def find_executable(*names: str) -> str | None:
    for name in names:
        found = shutil.which(name)
        if found:
            return found
    return None


def open_cv_config_dir(explicit: str | None = None) -> Path | None:
    """查找包含 OpenCVConfig.cmake 的目录，不做无界全盘扫描。"""
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit).expanduser())
    if os.environ.get("OpenCV_DIR"):
        candidates.append(Path(os.environ["OpenCV_DIR"]).expanduser())
    for prefix in os.environ.get("CMAKE_PREFIX_PATH", "").split(os.pathsep):
        if prefix.strip():
            candidates.append(Path(prefix.strip()).expanduser())

    preset_file = ROOT / "CMakePresets.json"
    if preset_file.is_file():
        try:
            presets = json.loads(preset_file.read_text(encoding="utf-8"))
            for preset in presets.get("configurePresets", []):
                configured = preset.get("cacheVariables", {}).get("OpenCV_DIR")
                if isinstance(configured, str) and configured:
                    candidates.append(Path(configured).expanduser())
        except (OSError, json.JSONDecodeError):
            pass

    # 常见安装布局；环境变量和 preset 始终优先。
    if os.name == "nt":
        candidates.extend(
            Path(value)
            for value in (
                r"C:\opencv\build",
                r"C:\opencv\cmake\opencv4",
                r"E:\opencv\cmake\opencv4",
            )
        )

    visited: set[str] = set()
    for candidate in candidates:
        try:
            candidate = candidate.resolve()
        except OSError:
            continue
        key = os.path.normcase(str(candidate))
        if key in visited:
            continue
        visited.add(key)
        for location in (
            candidate,
            candidate / "cmake" / "opencv4",
            candidate / "lib" / "cmake" / "opencv4",
            candidate / "build" / "cmake" / "opencv4",
            candidate / "build",
        ):
            if (location / "OpenCVConfig.cmake").is_file():
                return location.resolve()
    return None


def python_opencv() -> tuple[str, str]:
    try:
        import cv2  # type: ignore
        import numpy as np  # type: ignore

        return str(cv2.__version__), str(np.__version__)
    except Exception as exc:  # dependency is optional for C++-only setup
        return "不可用：" + str(exc), "不可用"


def load_manifest() -> list[dict[str, Any]]:
    if not MANIFEST.is_file():
        raise RuntimeError(f"找不到课程清单：{MANIFEST}")
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise RuntimeError("课程清单格式错误：根节点应为数组")
    return data


def print_doctor(opencv_dir: str | None) -> int:
    cmake = find_executable("cmake")
    print("=== RailVisionLab 环境体检 ===")
    print(f"仓库：{ROOT}")
    print(f"Python：{sys.executable} ({sys.version.split()[0]})")
    if cmake:
        result = subprocess.run([cmake, "--version"], capture_output=True, text=True, encoding="utf-8", errors="replace")
        first_line = (result.stdout or result.stderr).splitlines()
        print(f"CMake：{first_line[0] if first_line else '版本读取失败'}")
    else:
        print("CMake：未找到；Python 课程仍可检查")
    cv_version, np_version = python_opencv()
    print(f"Python OpenCV：{cv_version}")
    print(f"NumPy：{np_version}")
    config_dir = open_cv_config_dir(opencv_dir)
    print(f"C++ OpenCV CMake 配置：{config_dir if config_dir else '未定位（CMake 仍可尝试系统搜索路径）'}")
    print(f"课程条目：{len(load_manifest())}")
    return 0


def command_text(command: list[str]) -> str:
    return subprocess.list2cmdline(command) if os.name == "nt" else " ".join(command)


def run_logged(command: list[str], log_path: Path) -> int:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        result = subprocess.run(
            command,
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        output = (result.stdout or "") + (result.stderr or "")
        log_path.write_text(
            f"命令：{command_text(command)}\n退出码：{result.returncode}\n\n{output}",
            encoding="utf-8",
        )
        if result.returncode != 0:
            print(f"    失败详情已写入：{log_path}")
            tail = output.splitlines()[-12:]
            for line in tail:
                print("    " + line)
        return result.returncode
    except OSError as exc:
        log_path.write_text(f"命令：{command_text(command)}\n启动失败：{exc}\n", encoding="utf-8")
        print(f"    无法启动命令：{exc}")
        return 127


def build_all(opencv_dir: str | None, smoke_only: bool = False) -> int:
    cmake = find_executable("cmake")
    courses = load_manifest()
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    log_dir = BUILD_ROOT / "logs" / stamp
    log_dir.mkdir(parents=True, exist_ok=True)
    statuses: list[tuple[str, str, str]] = []
    config_dir = open_cv_config_dir(opencv_dir)
    cmake_args = [f"-DOpenCV_DIR={config_dir}"] if config_dir else []

    print("=== RailVisionLab smoke 构建 ===" if smoke_only else "=== RailVisionLab 一键构建 ===")
    print(f"Python：{sys.executable} ({sys.version.split()[0]})")
    print(f"CMake：{cmake or '未找到'}")
    cv_version, np_version = python_opencv()
    print(f"Python OpenCV：{cv_version}；NumPy：{np_version}")
    print(f"C++ OpenCV 配置：{config_dir or '未定位，将由 CMake 搜索'}")
    print(f"课程数量：{len(courses)}；逐课结果和构建日志：{log_dir}")

    # Python 课程只做语法构建，不运行学生代码或修改 work/。
    pycache = BUILD_ROOT / "pycache"
    for item in ([] if smoke_only else courses):
        day = int(item["day"])
        day_id = f"D{day:02d}"
        relative = Path(str(item.get("main_file", "")))
        suffix = relative.suffix.lower()
        starter = ROOT / "lessons" / f"d{day:02d}" / "starter" / relative.name
        if suffix == ".py":
            if not starter.is_file():
                detail = "starter 文件不存在"
                statuses.append((day_id, "不可用", detail))
                print(f"[{day_id}] 不可用：{detail}")
                continue
            try:
                pycache.mkdir(parents=True, exist_ok=True)
                target = pycache / f"{day_id.lower()}_{starter.stem}.pyc"
                py_compile.compile(str(starter), cfile=str(target), doraise=True)
                statuses.append((day_id, "Python 语法通过", str(starter.relative_to(ROOT))))
                print(f"[{day_id}] Python 语法通过：{starter.relative_to(ROOT)}")
            except (OSError, py_compile.PyCompileError) as exc:
                statuses.append((day_id, "构建失败", str(exc)))
                print(f"[{day_id}] Python 语法失败：{exc}")
        elif suffix == ".md":
            if starter.is_file():
                statuses.append((day_id, "手工课程", str(starter.relative_to(ROOT))))
                print(f"[{day_id}] 手工课程：无需编译")
            else:
                statuses.append((day_id, "不可用", "starter 文件不存在"))
                print(f"[{day_id}] 不可用：starter 文件不存在")

    cpp_courses = [] if smoke_only else [
        (int(item["day"]), ROOT / "lessons" / f"d{int(item['day']):02d}" / "starter" / Path(str(item.get("main_file", ""))).name)
        for item in courses
        if Path(str(item.get("main_file", ""))).suffix.lower() == ".cpp"
    ]
    cpp_courses = [(day, source) for day, source in cpp_courses if source.is_file()]
    missing_cpp = [] if smoke_only else [
        f"D{int(item['day']):02d}"
        for item in courses
        if Path(str(item.get("main_file", ""))).suffix.lower() == ".cpp"
        and not (ROOT / "lessons" / f"d{int(item['day']):02d}" / "starter" / Path(str(item.get("main_file", ""))).name).is_file()
    ]
    for day_id in missing_cpp:
        statuses.append((day_id, "不可用", "C++ starter 文件不存在"))
        print(f"[{day_id}] 不可用：C++ starter 文件不存在")

    cmake_ready = bool(cmake)
    smoke_build_ok = False
    if not cmake:
        print("[C++] 跳过 C++ smoke 与课程构建：找不到 CMake")
        statuses.append(("SMOKE", "构建失败", "找不到 CMake"))
    else:
        smoke_dir = BUILD_ROOT / "smoke"
        configure = [cmake, "-S", str(ROOT), "-B", str(smoke_dir), *cmake_args]
        print("[C++] 配置 smoke 目标……")
        configured = run_logged(configure, log_dir / "smoke-configure.log")
        if configured != 0:
            cmake_ready = False
            statuses.append(("SMOKE", "配置失败", str(log_dir / "smoke-configure.log")))
            print("[C++] smoke 配置失败；请检查 OpenCV_DIR 和 CMake 日志")
        else:
            built = run_logged(
                [cmake, "--build", str(smoke_dir), "--config", "Release", "--target", "railvision_smoke", "--parallel"],
                log_dir / "smoke-build.log",
            )
            smoke_build_ok = built == 0
            statuses.append(("SMOKE", "构建通过" if smoke_build_ok else "构建失败", str(smoke_dir)))
            print(f"[SMOKE] {'构建通过' if smoke_build_ok else '构建失败'}")

    if cpp_courses and not cmake_ready:
        for day, source in cpp_courses:
            statuses.append((f"D{day:02d}", "跳过", "CMake 或 C++ OpenCV 不可用"))
            print(f"[D{day:02d}] 跳过 C++：CMake/OpenCV 环境尚不可用")
    elif cmake and cmake_ready:
        for day, source in cpp_courses:
            build_dir = BUILD_ROOT / f"lesson-d{day:02d}"
            label = f"D{day:02d}"
            print(f"[{label}] 配置并构建 C++ starter：{source.relative_to(ROOT)}")
            configured = run_logged(
                [cmake, "-S", str(ROOT), "-B", str(build_dir), *cmake_args, f"-DLESSON_SOURCE={source}"],
                log_dir / f"{label.lower()}-configure.log",
            )
            if configured != 0:
                statuses.append((label, "配置失败", str(log_dir / f"{label.lower()}-configure.log")))
                continue
            built = run_logged(
                [cmake, "--build", str(build_dir), "--config", "Release", "--target", "railvision_lesson", "--parallel"],
                log_dir / f"{label.lower()}-build.log",
            )
            statuses.append((label, "构建通过" if built == 0 else "构建失败", str(source.relative_to(ROOT))))
            print(f"[{label}] {'构建通过' if built == 0 else '构建失败'}")

    report = {
        "created_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "python": sys.executable,
        "cmake": cmake,
        "opencv_config_dir": str(config_dir) if config_dir else None,
        "smoke_built": smoke_build_ok,
        "results": [{"item": name, "status": status, "detail": detail} for name, status, detail in statuses],
    }
    report_path = log_dir / "summary.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    passed = sum(status in ("构建通过", "Python 语法通过", "手工课程") for _, status, _ in statuses)
    failed = sum(status in ("构建失败", "配置失败") for _, status, _ in statuses)
    unavailable = sum(status in ("不可用", "跳过") for _, status, _ in statuses)
    print("=== 构建汇总 ===")
    print(f"通过/可用：{passed}；失败：{failed}；不可用/跳过：{unavailable}")
    print(f"Smoke：{'通过' if smoke_build_ok else '未通过或未构建'}")
    print(f"汇总日志：{report_path}")
    if failed:
        return 2
    if cpp_courses and (not cmake or not cmake_ready):
        return 2
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="自动检测 Python、CMake、OpenCV 并构建可用课程")
    parser.add_argument("--opencv-dir", help="OpenCVConfig.cmake 所在目录；默认检查环境变量、CMake preset 和常见路径")
    parser.add_argument("--doctor", action="store_true", help="只检查工具链和 OpenCV，不执行构建")
    parser.add_argument("--all", action="store_true", help="兼容统一入口，构建全部可用课程")
    parser.add_argument("--smoke-only", action="store_true", help="只构建 C++ smoke 目标")
    args = parser.parse_args()
    try:
        return print_doctor(args.opencv_dir) if args.doctor else build_all(args.opencv_dir, smoke_only=args.smoke_only)
    except (OSError, RuntimeError, ValueError, json.JSONDecodeError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
