#!/usr/bin/env python3
"""运行单课、全课参考夹具，或使用 OpenCV DNN 执行指定 ONNX 模型。"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
from pathlib import Path
import subprocess
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "lab.py"
LOG_ROOT = ROOT / "build" / "automation" / "run-logs"


def log_path(label: str) -> Path:
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    folder = LOG_ROOT / stamp
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f"{label}.log"


def resolve_path(value: str) -> Path:
    path = Path(value).expanduser()
    return path if path.is_absolute() else (ROOT / path).resolve()


def command_string(command: list[str]) -> str:
    return subprocess.list2cmdline(command) if sys.platform.startswith("win") else " ".join(command)


def run_lab(arguments: list[str], label: str) -> int:
    command = [sys.executable, str(LAB), *arguments]
    print(f"命令：{command_string(command)}")
    print(f"工作目录：{ROOT}")
    path = log_path(label)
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
    except OSError as exc:
        path.write_text(f"命令：{command_string(command)}\n启动失败：{exc}\n", encoding="utf-8")
        print(f"启动失败：{exc}\n日志：{path}")
        return 127
    output = (result.stdout or "") + (result.stderr or "")
    path.write_text(f"命令：{command_string(command)}\n退出码：{result.returncode}\n\n{output}", encoding="utf-8")
    if output:
        print(output, end="" if output.endswith("\n") else "\n")
    print(f"退出码：{result.returncode}")
    print(f"中文运行日志：{path}")
    return result.returncode


def dnn_infer(args: argparse.Namespace) -> int:
    model_path = resolve_path(args.model)
    image_path = resolve_path(args.image)
    path = log_path("dnn-inference")
    print("=== OpenCV DNN 推理 ===")
    print(f"模型：{model_path}")
    print(f"输入图像：{image_path}")
    print(f"ONNX 输入尺寸：{args.width}x{args.height}")
    print(f"缩放系数：{args.scale:g}；BGR→RGB：{'是' if args.swap_rb else '否'}；裁剪：{'是' if args.crop else '否'}")
    if not model_path.is_file():
        print(f"错误：找不到模型文件：{model_path}")
        path.write_text(f"模型文件不存在：{model_path}\n", encoding="utf-8")
        return 2
    if not image_path.is_file():
        print(f"错误：找不到输入图像：{image_path}")
        path.write_text(f"输入图像不存在：{image_path}\n", encoding="utf-8")
        return 2

    transcript: list[str] = []
    try:
        import cv2  # type: ignore

        image = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
        if image is None or image.size == 0:
            raise RuntimeError(f"OpenCV 无法读取图像：{image_path}")
        network = cv2.dnn.readNetFromONNX(str(model_path))
        if network.empty():
            raise RuntimeError("OpenCV 已加载模型，但网络为空")
        blob = cv2.dnn.blobFromImage(
            image,
            scalefactor=args.scale,
            size=(args.width, args.height),
            mean=tuple(args.mean),
            swapRB=args.swap_rb,
            crop=args.crop,
        )
        network.setPreferableBackend(cv2.dnn.DNN_BACKEND_OPENCV)
        network.setPreferableTarget(cv2.dnn.DNN_TARGET_CPU)
        network.setInput(blob)
        output_names = network.getUnconnectedOutLayersNames()
        if output_names:
            raw_outputs = network.forward(output_names)
            if not isinstance(raw_outputs, (tuple, list)):
                raw_outputs = [raw_outputs]
        else:
            raw_outputs = [network.forward()]
        outputs = []
        for index, output in enumerate(raw_outputs):
            array = output
            record: dict[str, Any] = {
                "index": index,
                "shape": [int(dimension) for dimension in array.shape],
                "dtype": str(array.dtype),
                "elements": int(array.size),
            }
            if array.size:
                record["min"] = float(array.min())
                record["max"] = float(array.max())
                record["mean"] = float(array.mean())
            outputs.append(record)
        summary = {
            "status": "SUCCESS",
            "backend": "OpenCV DNN CPU",
            "opencv_version": str(cv2.__version__),
            "model": str(model_path),
            "image": str(image_path),
            "image_shape": [int(dimension) for dimension in image.shape],
            "blob_shape": [int(dimension) for dimension in blob.shape],
            "preprocess": {
                "size": [args.width, args.height],
                "scale": args.scale,
                "mean": list(args.mean),
                "swap_rb": args.swap_rb,
                "crop": args.crop,
            },
            "outputs": outputs,
            "note": "只记录模型输出形状和数值范围；类别含义需按模型定义解释。",
        }
        transcript.append(json.dumps(summary, ensure_ascii=False, indent=2))
        path.write_text("DNN 推理成功\n\n" + transcript[0] + "\n", encoding="utf-8")
        print("推理成功：")
        print(transcript[0])
        print(f"中文运行日志：{path}")
        return 0
    except Exception as exc:
        message = f"DNN 推理失败：{type(exc).__name__}: {exc}"
        path.write_text(message + "\n", encoding="utf-8")
        print(message)
        print("请确认 ONNX 模型输入尺寸、通道顺序、均值和缩放参数与模型训练配置一致。")
        print(f"中文运行日志：{path}")
        return 2


def main() -> int:
    parser = argparse.ArgumentParser(description="RailVisionLab 单课、参考检查与 DNN 运行入口")
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--day", type=int, choices=range(1, 26), help="运行指定课程")
    selection.add_argument("--all-reference", action="store_true", help="执行 D01-D25 全课独立参考夹具检查")
    selection.add_argument("--dnn-model", dest="model", help="使用 OpenCV DNN 运行指定 ONNX 模型")
    parser.add_argument("--complete", action="store_true", help="运行完整课程示例，而不是学生骨架")
    parser.add_argument("--image", help="DNN 输入图片路径（相对仓库根目录或绝对路径）")
    parser.add_argument("--reference", action="store_true", help="指定课程时运行参考版")
    parser.add_argument("--track", choices=("vision", "3d", "deploy"), default="vision", help="课程路线；D23 可用 deploy")
    parser.add_argument("--width", type=int, default=640, help="DNN 输入宽度，默认 640")
    parser.add_argument("--height", type=int, default=640, help="DNN 输入高度，默认 640")
    parser.add_argument("--scale", type=float, default=1.0 / 255.0, help="blobFromImage 缩放系数，默认 1/255")
    parser.add_argument("--mean", type=float, nargs=3, default=(0.0, 0.0, 0.0), metavar=("B", "G", "R"), help="BGR 均值，默认 0 0 0")
    parser.add_argument("--swap-rb", action="store_true", help="预处理时交换 B/R 通道")
    parser.add_argument("--crop", action="store_true", help="缩放后中心裁剪到指定输入尺寸")
    args = parser.parse_args()

    if args.complete:
        complete_args = [sys.executable, str(ROOT / "tools" / "full_course.py")]
        if args.all_reference:
            complete_args.append("--all")
        elif args.day is not None:
            complete_args.extend(["--day", f"{args.day:02d}"])
        else:
            parser.error("--complete 需要同时提供 --day 或 --all-reference")
        if args.track:
            complete_args.extend(["--track", args.track])
        print(f"命令：{command_string(complete_args)}")
        result = subprocess.run(complete_args, cwd=ROOT, text=True, encoding="utf-8", errors="replace", check=False)
        print(result.stdout or "", end="")
        if result.stderr:
            print(result.stderr, end="")
        return result.returncode
    if args.dnn_model is not None:
        if not args.image:
            parser.error("指定 --dnn-model 时必须同时提供 --image")
        if args.width < 1 or args.height < 1 or not math.isfinite(args.scale):
            parser.error("DNN 尺寸必须为正数，缩放系数必须为有限数")
        return dnn_infer(args)
    if args.image:
        parser.error("--image 只适用于 --dnn-model")
    if args.day is None and not args.all_reference:
        parser.error("请提供 --day、--all-reference、--complete 或 --dnn-model")
    if args.reference and args.all_reference:
        parser.error("--all-reference 已经表示全课参考检查")
    if args.all_reference:
        return run_lab(["check", "--all", "--ref", "--track", args.track], "all-reference")
    lab_args = ["run", f"{args.day:02d}", "--track", args.track]
    if args.reference:
        lab_args.append("--ref")
    return run_lab(lab_args, f"d{args.day:02d}-{'reference' if args.reference else 'student'}")


if __name__ == "__main__":
    raise SystemExit(main())
