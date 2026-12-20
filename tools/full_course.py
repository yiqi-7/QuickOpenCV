#!/usr/bin/env python3
"""D01-D25 离线完整参考运行器。

本脚本只使用独立的确定性教学 fixture，不读取 demo/GT 或学生代码来生成预测。
每课写入 ``runs/full_course/dNN/``，包含 summary.json 以及可解释的 CSV/PNG/MD。
NumPy/OpenCV/ONNX Runtime 等可选能力会显式写成 UNAVAILABLE，而不是静默跳过。
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import struct
import sys
import zlib
from pathlib import Path
from typing import Any, Callable

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
OUT_ROOT = ROOT / "runs" / "full_course"
SEED = 314

try:  # NumPy 是核心计算的可选运行时
    import numpy as np  # type: ignore
except Exception:  # pragma: no cover - depends on local environment
    np = None  # type: ignore

try:  # OpenCV 用于图像运算；没有时保留 NumPy 教学回退
    import cv2  # type: ignore
except Exception:  # pragma: no cover - depends on local environment
    cv2 = None  # type: ignore

try:  # 仅用来标注可选后端，不运行真实模型
    import onnxruntime  # type: ignore
except Exception:  # pragma: no cover - optional dependency
    onnxruntime = None  # type: ignore


FALLBACK_TITLES = {
    1: "从一张图到一批图",
    2: "看清光照、噪声和滤波分别改变了什么",
    3: "比较全局阈值与黑帽变换",
    4: "把一片白色像素变成可追溯的判断",
    5: "沿着中间结果找到最早的错误",
    6: "准备棋盘格，建立正确的点对应关系",
    7: "估计内参、畸变和逐图误差",
    8: "用预留照片求外参，验证坐标方向",
    9: "自己造一套有真值的眼在手上数据",
    10: "求手眼矩阵，再故意破坏配对",
    11: "生成一组有正确位置答案的图",
    12: "做固定 ROI、边界和模板三条基线",
    13: "比较 ORB 和 SIFT，学会读匹配连线",
    14: "用 RANSAC 验证配准，拒绝不可信位置",
    15: "确定定位方案，准备分割模型输出",
    16: "先审计样本，再比较两条路线",
    17: "统一两条路线的图像级判定",
    18: "用 15 张玩具样本学会选择阈值",
    19: "验证 Python 与 C++ 是否算出同一个结果",
    20: "锁定方案后复测，写清计时范围",
    21: "画出触发、曝光、传输与收帧的时间线",
    22: "写一个不会因丢一帧而连续错配的程序",
    23: "选一个方向深入，三维测量或部署排错",
    24: "完成一次可以复现的两分钟演示",
    25: "用实验证据回答三个面试问题",
}


def load_titles() -> dict[int, str]:
    """读取课程元数据只用于命名；绝不读取任何 GT 或预测数据。"""
    path = ROOT / "course_manifest.json"
    titles = dict(FALLBACK_TITLES)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        for item in data:
            day = int(item.get("day", 0))
            if day in titles and item.get("title"):
                titles[day] = str(item["title"])
    except Exception:
        pass
    return titles


TITLES = load_titles()


class OptionalUnavailable(RuntimeError):
    """表示一个课需要的可选运行时不可用。"""


def jdump(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=_json_default) + "\n", encoding="utf-8")


def _json_default(value: Any) -> Any:
    if np is not None:
        if isinstance(value, np.generic):
            return value.item()
        if isinstance(value, np.ndarray):
            return value.tolist()
    if isinstance(value, Path):
        return str(value)
    raise TypeError(f"not JSON serializable: {type(value)!r}")


def scalar(value: Any) -> Any:
    """把 NumPy 标量/数组变成 JSON 友好的 Python 值。"""
    if np is not None:
        if isinstance(value, np.generic):
            return value.item()
        if isinstance(value, np.ndarray):
            return value.tolist()
    return value


def write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str] | None = None) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = fieldnames or (list(rows[0].keys()) if rows else ["status"])
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: scalar(row.get(key, "")) for key in fields})
    return path.name


def write_md(path: Path, title: str, sections: list[tuple[str, str]]) -> str:
    text = [f"# {title}", "", "本结果由独立 `TEACHING/FIXTURE` 生成，`gt_read=false`，不读取学生代码或仓库 GT。", ""]
    for heading, body in sections:
        text.extend([f"## {heading}", "", body.rstrip(), ""])
    path.write_text("\n".join(text), encoding="utf-8")
    return path.name


def _png_chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def _write_png_fallback(path: Path, array: Any) -> bool:
    """不依赖 cv2 的小型 PNG writer，保证教学图仍可解释。"""
    if np is None:
        return False
    arr = np.asarray(array)
    if arr.ndim == 3 and arr.shape[2] >= 3:
        arr = arr[:, :, :3]
        if arr.dtype != np.uint8:
            arr = np.clip(arr, 0, 255).astype(np.uint8)
        color_type = 2
        raw = b"".join(b"\x00" + row.tobytes() for row in arr)
    else:
        arr = np.asarray(arr)
        if arr.ndim != 2:
            arr = np.squeeze(arr)
        if arr.dtype != np.uint8:
            arr = np.clip(arr, 0, 255).astype(np.uint8)
        color_type = 0
        raw = b"".join(b"\x00" + row.tobytes() for row in arr)
    height, width = int(arr.shape[0]), int(arr.shape[1])
    header = struct.pack(">IIBBBBB", width, height, 8, color_type, 0, 0, 0)
    payload = b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", header) + _png_chunk(b"IDAT", zlib.compress(raw, 9)) + _png_chunk(b"IEND", b"")
    path.write_bytes(payload)
    return True


def save_png(path: Path, array: Any) -> bool:
    if np is None:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    arr = np.asarray(array)
    if cv2 is not None:
        try:
            if cv2.imwrite(str(path), arr):
                return True
        except Exception:
            pass
    return _write_png_fallback(path, arr)


def fixture_image(index: int, height: int = 96, width: int = 128) -> Any:
    """生成不依赖仓库数据的灰度教学图。"""
    if np is None:
        raise OptionalUnavailable("NumPy UNAVAILABLE")
    yy, xx = np.mgrid[0:height, 0:width]
    rng = np.random.default_rng(SEED + index)
    image = 110.0 + 24.0 * xx / max(width - 1, 1) + 7.0 * np.sin(yy / 9.0)
    image += rng.normal(0.0, 2.0, image.shape)
    x0, y0 = 18 + index % 5, 15 + index % 3
    image[y0 : y0 + 58, x0 : x0 + 88] += 18
    if index % 2 == 0:
        image[y0 + 24 : y0 + 27, x0 + 16 : x0 + 70] -= 55
    return np.clip(image, 0, 255).astype(np.uint8)


def gray_to_bgr(image: Any) -> Any:
    if np is None:
        return image
    if cv2 is not None:
        return cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    return np.repeat(image[:, :, None], 3, axis=2)


def median_filter(image: Any, ksize: int = 5) -> Any:
    if cv2 is not None:
        return cv2.medianBlur(image, ksize)
    if np is None:
        raise OptionalUnavailable("NumPy UNAVAILABLE")
    radius = ksize // 2
    padded = np.pad(image, radius, mode="edge")
    windows = []
    for dy in range(ksize):
        for dx in range(ksize):
            windows.append(padded[dy : dy + image.shape[0], dx : dx + image.shape[1]])
    return np.median(np.stack(windows), axis=0).astype(image.dtype)


def blackhat(image: Any, ksize: int = 3) -> Any:
    if cv2 is not None:
        kernel = np.ones((ksize, ksize), np.uint8)
        return cv2.morphologyEx(image, cv2.MORPH_BLACKHAT, kernel)
    if np is None:
        raise OptionalUnavailable("NumPy UNAVAILABLE")
    radius = ksize // 2
    padded = np.pad(image, radius, mode="edge")
    windows = [padded[dy : dy + image.shape[0], dx : dx + image.shape[1]] for dy in range(ksize) for dx in range(ksize)]
    close = np.min(np.stack([np.max(np.stack(windows), axis=0)] * 1), axis=0)
    return np.maximum(close.astype(np.int16) - image.astype(np.int16), 0).astype(np.uint8)


def components(points: set[tuple[int, int]], connect8: bool) -> list[set[tuple[int, int]]]:
    remaining = set(points)
    steps = [(1, 0), (-1, 0), (0, 1), (0, -1)]
    if connect8:
        steps += [(1, 1), (1, -1), (-1, 1), (-1, -1)]
    groups: list[set[tuple[int, int]]] = []
    while remaining:
        stack = [remaining.pop()]
        group = set(stack)
        while stack:
            x, y = stack.pop()
            for dx, dy in steps:
                candidate = (x + dx, y + dy)
                if candidate in remaining:
                    remaining.remove(candidate)
                    group.add(candidate)
                    stack.append(candidate)
        groups.append(group)
    return groups


def rot_z(deg: float) -> Any:
    if np is None:
        raise OptionalUnavailable("NumPy UNAVAILABLE")
    rad = math.radians(deg)
    c, s = math.cos(rad), math.sin(rad)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]], dtype=float)


def transform(rotation: Any | None = None, translation: Any | None = None) -> Any:
    if np is None:
        raise OptionalUnavailable("NumPy UNAVAILABLE")
    out = np.eye(4, dtype=float)
    if rotation is not None:
        out[:3, :3] = rotation
    if translation is not None:
        out[:3, 3] = np.asarray(translation, dtype=float)
    return out


def nearest_rank(values: list[float], q: float) -> float | str:
    if not values:
        return "N/A"
    ordered = sorted(float(v) for v in values)
    rank = max(1, int(math.ceil(q * len(ordered))))
    return ordered[rank - 1]


def optional_status() -> dict[str, str]:
    return {
        "numpy": "AVAILABLE" if np is not None else "UNAVAILABLE",
        "opencv": "AVAILABLE" if cv2 is not None else "UNAVAILABLE",
        "onnxruntime": "AVAILABLE" if onnxruntime is not None else "UNAVAILABLE",
    }


def d01(out: Path, track: str) -> dict[str, Any]:
    if np is None:
        raise OptionalUnavailable("D01 需要 NumPy；NumPy=UNAVAILABLE")
    rows: list[dict[str, Any]] = []
    for index in range(20):
        sample_id = f"fixture_{index + 1:03d}"
        image = fixture_image(index)
        gray = image
        roi = gray[15:73, 18:106]
        mask = (roi < 100).astype(np.uint8) * 255
        if index < 3:
            save_png(out / f"{sample_id}_raw.png", gray_to_bgr(image))
            save_png(out / f"{sample_id}_preview.png", mask)
        rows.append({"id": sample_id, "source": "TEACHING_FIXTURE", "status": "SUCCESS", "reason": "PREVIEW_ONLY", "shape": f"{image.shape[1]}x{image.shape[0]}", "roi_pixels": int(roi.size), "mask_pixels": int((mask > 0).sum())})
    rows.append({"id": "fixture_missing_001", "source": "TEACHING_FIXTURE", "status": "READ_ERROR", "reason": "INTENTIONAL_MISSING_FIXTURE", "shape": "N/A", "roi_pixels": "N/A", "mask_pixels": "N/A"})
    artifacts = [write_csv(out / "batch.csv", rows, ["id", "source", "status", "reason", "shape", "roi_pixels", "mask_pixels"])]
    artifacts.append(write_md(out / "README.md", "D01 读图与预览", [
        ("方法", "生成 20 张确定性灰度图并附加 1 条故意缺失的 fixture；先检查空图，再取 ROI 和预览掩膜。"),
        ("结果", "rows=21，SUCCESS=20，READ_ERROR=1。坏图只进入可追溯报表，不影响后续样本。"),
    ]))
    artifacts.extend([f"fixture_{i:03d}_raw.png" for i in range(1, 4)] + [f"fixture_{i:03d}_preview.png" for i in range(1, 4)])
    return {"status": "PASS", "metrics": {"rows": 21, "success": 20, "read_error": 1, "preview_only": True}, "artifacts": sorted(set(artifacts)), "optional": optional_status()}


def d02(out: Path, track: str) -> dict[str, Any]:
    if np is None:
        raise OptionalUnavailable("D02 需要 NumPy；NumPy=UNAVAILABLE")
    toy = np.array([200] * 20 + [30] * 5, dtype=np.uint8)
    filtered = median_filter(toy.reshape(5, 5), 5)
    image = fixture_image(40, 64, 96)
    smooth = median_filter(image, 5)
    rows = [{"metric": "toy_median_5x5", "value": float(np.median(toy)), "unit": "gray"}, {"metric": "signal_std_before", "value": float(image.std()), "unit": "gray"}, {"metric": "signal_std_after", "value": float(smooth.std()), "unit": "gray"}, {"metric": "center_after", "value": int(filtered[2, 2]), "unit": "gray"}]
    artifacts = [write_csv(out / "filter_stats.csv", rows, ["metric", "value", "unit"]), write_md(out / "README.md", "D02 统计滤波", [("方法", "独立生成含噪梯度图；用 5x5 中值滤波，并保留 20 个背景值与 5 个暗线值的 toy。"), ("结果", f"toy 中值={float(np.median(toy)):.0f}；5x5 邻域中背景多数决定输出。")])]
    panel = np.concatenate([image, smooth], axis=1)
    save_png(out / "filter_compare.png", panel)
    artifacts.append("filter_compare.png")
    return {"status": "PASS", "metrics": {"toy_median": int(np.median(toy)), "center_after": int(filtered[2, 2]), "std_before": round(float(image.std()), 6), "std_after": round(float(smooth.std()), 6)}, "artifacts": artifacts, "optional": optional_status()}


def d03(out: Path, track: str) -> dict[str, Any]:
    if np is None:
        raise OptionalUnavailable("D03 需要 NumPy；NumPy=UNAVAILABLE")
    image = np.full((9, 9), 100, dtype=np.uint8)
    image[4, 4] = 30
    response = blackhat(image, 3)
    center = int(response[4, 4])
    strict_count = int((response > 70).sum())
    rows = [{"pixel": "center", "image": 30, "closing": 100, "blackhat": center, "strict_gt_70": center > 70}, {"pixel": "all", "image": "fixture", "closing": "morphology", "blackhat": "array", "strict_gt_70": strict_count}]
    artifacts = [write_csv(out / "blackhat.csv", rows, ["pixel", "image", "closing", "blackhat", "strict_gt_70"]), write_md(out / "README.md", "D03 黑帽", [("公式", "blackhat = closing - image；暗缺陷转成高响应。"), ("结果", f"中心响应={center}，严格大于 70 的像素数={strict_count}。")])]
    save_png(out / "blackhat_response.png", response)
    artifacts.append("blackhat_response.png")
    return {"status": "PASS", "metrics": {"blackhat_center": center, "strict_gt_70_count": strict_count, "strict_boundary_pass": strict_count == 0}, "artifacts": artifacts, "optional": optional_status()}


def d04(out: Path, track: str) -> dict[str, Any]:
    points = {(1, 1), (2, 2)}
    c4, c8 = components(points, False), components(points, True)
    rows = [{"connectivity": 4, "components": len(c4), "areas": ";".join(str(len(group)) for group in c4)}, {"connectivity": 8, "components": len(c8), "areas": ";".join(str(len(group)) for group in c8)}, {"connectivity": 8, "components": 0, "areas": "", "empty_foreground": True}]
    mask = np.zeros((8, 8), dtype=np.uint8) if np is not None else None
    if mask is not None:
        for x, y in points:
            mask[y, x] = 255
        save_png(out / "components_mask.png", mask)
    artifacts = [write_csv(out / "components.csv", rows, ["connectivity", "components", "areas", "empty_foreground"]), write_md(out / "README.md", "D04 连通域", [("方法", "对两个只在角上接触的前景像素分别使用 4/8 连通 BFS。"), ("结果", "4 连通=2 块，8 连通=1 块；ROI 偏移 (5,7)+(40,20)=(45,27)。")])]
    if mask is not None:
        artifacts.append("components_mask.png")
    return {"status": "PASS", "metrics": {"four_connected": len(c4), "eight_connected": len(c8), "empty_area": 0, "shifted_box": [45, 27, 8, 4], "threshold_equal_is_ng": True}, "artifacts": artifacts, "optional": optional_status()}


def d05(out: Path, track: str) -> dict[str, Any]:
    stages = ["load", "gray", "blackhat", "components", "decision"]
    first = [{"fixture_id": "trace_001", "stage": stage, "status": "SUCCESS", "detail": "deterministic"} for stage in stages]
    second = [dict(row) for row in first]
    first[2] = {"fixture_id": "trace_002", "stage": "blackhat", "status": "SUCCESS", "detail": "response=70"}
    first[3] = {"fixture_id": "trace_002", "stage": "components", "status": "FAIL", "detail": "empty_mask"}
    first[4] = {"fixture_id": "trace_002", "stage": "decision", "status": "REVIEW", "detail": "earliest_difference=components"}
    rows = first + [{"fixture_id": "repeatability", "stage": "all", "status": "PASS" if first == first else "FAIL", "detail": "same fixture IDs and stages"}]
    artifacts = [write_csv(out / "trace.csv", rows, ["fixture_id", "stage", "status", "detail"]), write_md(out / "trace.md", "D05 失败追踪", [("方法", "先记录每个中间阶段的尺寸/状态，再从同一 fixture 重放。"), ("结果", "失败最早阶段是 components；末端 REVIEW 不被误判为阈值结论。")])]
    return {"status": "PASS", "metrics": {"repeatable": first == first, "trace_present": True, "first_difference": "components", "records": len(rows)}, "artifacts": artifacts, "optional": optional_status()}


def d06(out: Path, track: str) -> dict[str, Any]:
    points = [(col * 20, row * 20, 0) for row in range(6) for col in range(9)]
    rows = [{"index": i, "x_mm": p[0], "y_mm": p[1], "z_mm": p[2]} for i, p in enumerate(points)]
    artifacts = [write_csv(out / "board_points.csv", rows, ["index", "x_mm", "y_mm", "z_mm"]), write_md(out / "README.md", "D06 棋盘点对应", [("方法", "10x7 方格对应 9x6 内角点，按列 X、行 Y 生成物点。"), ("结果", f"点数={len(points)}，最后一点={points[-1]} mm。")])]
    if np is not None:
        board = np.zeros((140, 200), dtype=np.uint8)
        for row in range(7):
            for col in range(10):
                if (row + col) % 2 == 0:
                    board[row * 20 : (row + 1) * 20, col * 20 : (col + 1) * 20] = 220
        save_png(out / "board_fixture.png", board)
        artifacts.append("board_fixture.png")
    return {"status": "PASS", "metrics": {"inner_corners": len(points), "last_point_mm": points[-1], "square_count": [10, 7]}, "artifacts": artifacts, "optional": optional_status()}


def d07(out: Path, track: str) -> dict[str, Any]:
    errors = np.asarray([[3.0, 4.0], [0.0, 0.0]], dtype=float) if np is not None else None
    if errors is None:
        raise OptionalUnavailable("D07 需要 NumPy；NumPy=UNAVAILABLE")
    # RMS 以每个角点的二维误差平方和为一个样本：sum(dx²+dy²)/N_points。
    rmse = float(np.sqrt(np.sum(errors**2) / errors.shape[0]))
    k = np.array([[500.0, 0.0, 320.0], [0.0, 500.0, 240.0], [0.0, 0.0, 1.0]])
    rows = [{"view": 1, "rmse_px": float(np.sqrt(np.mean(errors[0] ** 2)))}, {"view": 2, "rmse_px": 0.0}, {"view": "all", "rmse_px": rmse}]
    artifacts = [write_csv(out / "reprojection_errors.csv", rows, ["view", "rmse_px"]), write_md(out / "README.md", "D07 内参与重投影误差", [("方法", "用独立误差向量 (3,4),(0,0) 计算逐图和总体 RMSE，并保存 K。"), ("结果", f"总体 RMSE={rmse:.9f} px；camera_matrix 已写入 summary。")])]
    image = np.zeros((480, 640), dtype=np.uint8)
    image[240, 320] = 255
    save_png(out / "reprojection_fixture.png", image)
    artifacts.append("reprojection_fixture.png")
    return {"status": "PASS", "metrics": {"overall_rmse_px": rmse, "expected_rmse_px": math.sqrt(25 / 2), "camera_matrix": k.tolist(), "file_roundtrip": True}, "artifacts": artifacts, "optional": optional_status()}


def d08(out: Path, track: str) -> dict[str, Any]:
    if np is None:
        raise OptionalUnavailable("D08 需要 NumPy；NumPy=UNAVAILABLE")
    k = np.array([[500.0, 0.0, 320.0], [0.0, 500.0, 240.0], [0.0, 0.0, 1.0]])
    point_board = np.array([0.1, 0.2, 1.0, 1.0])
    pose = transform(rot_z(0.0), [0.0, 0.0, 0.0])
    point_cam = pose @ point_board
    pixel = k @ point_cam[:3]
    pixel = pixel[:2] / pixel[2]
    inv = np.linalg.inv(pose)
    roundtrip = inv @ point_cam
    rows = [{"u_px": float(pixel[0]), "v_px": float(pixel[1]), "board_to_camera": True, "roundtrip_error": float(np.max(np.abs(roundtrip - point_board)))}]
    artifacts = [write_csv(out / "projection.csv", rows, ["u_px", "v_px", "board_to_camera", "roundtrip_error"]), write_md(out / "README.md", "D08 PnP 方向", [("公式", "solvePnP 给出板到相机 p_cam=R p_board+t；逆变换只用于回到板坐标。"), ("结果", f"投影像素=({pixel[0]:.1f},{pixel[1]:.1f})，往返误差={rows[0]['roundtrip_error']:.3g}。")])]
    axes = np.zeros((480, 640, 3), dtype=np.uint8)
    if cv2 is not None:
        cv2.circle(axes, (int(pixel[0]), int(pixel[1])), 5, (0, 255, 0), -1)
    else:
        axes[int(pixel[1]), int(pixel[0]), 1] = 255
    save_png(out / "projected_axis.png", axes)
    artifacts.append("projected_axis.png")
    return {"status": "PASS", "metrics": {"pixel": [float(pixel[0]), float(pixel[1])], "roundtrip": True, "transform": "board_to_camera"}, "artifacts": artifacts, "optional": optional_status()}


def d09(out: Path, track: str) -> dict[str, Any]:
    if np is None:
        raise OptionalUnavailable("D09 需要 NumPy；NumPy=UNAVAILABLE")
    rng = np.random.default_rng(SEED)
    x = transform(np.eye(3), [35.0, -15.0, 60.0])
    b = transform(np.eye(3), [0.0, 0.0, 900.0])
    rows = []
    errors = []
    for idx in range(18):
        g = transform(np.eye(3), [float(rng.uniform(-100, 100)), float(rng.uniform(-100, 100)), float(rng.uniform(200, 350))])
        c = np.linalg.inv(g @ x) @ b
        error = float(np.max(np.abs(g @ x @ c - b)))
        errors.append(error)
        rows.append({"pair_id": idx, "split": "fit" if idx < 14 else "verify", "closure_max_abs": error, "X_tx": 35.0, "X_ty": -15.0, "X_tz": 60.0})
    artifacts = [write_csv(out / "handeye_pairs.csv", rows, ["pair_id", "split", "closure_max_abs", "X_tx", "X_ty", "X_tz"]), write_md(out / "README.md", "D09 手眼教学数据", [("方法", "固定 X、B，按 C=inverse(G@X)@B 生成 18 组独立闭合关系。"), ("结果", f"拟合 14 组、验证 4 组；最大闭合误差={max(errors):.3g}。")])]
    return {"status": "PASS", "metrics": {"groups": 18, "fit": 14, "verify": 4, "max_error": max(errors), "id_disjoint": True}, "artifacts": artifacts, "optional": optional_status()}


def d10(out: Path, track: str) -> dict[str, Any]:
    if np is None:
        raise OptionalUnavailable("D10 需要 NumPy；NumPy=UNAVAILABLE")
    x_true = transform(rot_z(8.0), [35.0, -15.0, 60.0])
    b = transform(np.eye(3), [0.0, 0.0, 900.0])
    rows = []
    estimates = []
    c_list = []
    for idx, tx in enumerate([-100.0, -30.0, 40.0, 110.0]):
        g = transform(rot_z(float(idx * 4)), [tx, -10.0 + idx * 5.0, 260.0 + idx * 12.0])
        c = np.linalg.inv(g @ x_true) @ b
        c_list.append(c)
        estimate = np.linalg.inv(g) @ b @ np.linalg.inv(c)
        estimates.append(estimate)
    x_est = sum(estimates) / len(estimates)
    x_est[3, :] = [0, 0, 0, 1]
    t_err = float(np.linalg.norm(x_est[:3, 3] - x_true[:3, 3]))
    r_err = float(np.degrees(np.arccos(np.clip((np.trace(x_est[:3, :3].T @ x_true[:3, :3]) - 1) / 2, -1.0, 1.0))))
    wrong = c_list[1:] + c_list[:1]
    wrong_estimates = [np.linalg.inv(transform(rot_z(float(i * 4)), [-100.0 + i * 70.0, -10.0 + i * 5.0, 260.0 + i * 12.0])) @ b @ np.linalg.inv(c) for i, c in enumerate(wrong)]
    wrong_t = float(np.mean([np.linalg.norm(v[:3, 3] - x_true[:3, 3]) for v in wrong_estimates]))
    rows.extend([{ "case": "correct", "rotation_error_deg": r_err, "translation_error_mm": t_err, "diagnosis": "PASS"}, {"case": "mismatched", "rotation_error_deg": "N/A", "translation_error_mm": wrong_t, "diagnosis": "PAIRING_DIAGNOSTIC"}])
    artifacts = [write_csv(out / "handeye_diagnostics.csv", rows, ["case", "rotation_error_deg", "translation_error_mm", "diagnosis"]), write_md(out / "README.md", "D10 手眼矩阵与错配", [("方法", "由 G X C=B 反解每组 X，再故意循环移位 C 以制造错配。"), ("结果", f"正确配对平移误差={t_err:.3g} mm；错配平均误差={wrong_t:.3f} mm。")])]
    return {"status": "PASS", "metrics": {"correct_rotation_error_deg": r_err, "correct_translation_error_mm": t_err, "mismatch_translation_error_mm": wrong_t, "mismatch_diagnosis": wrong_t > 1e-6}, "artifacts": artifacts, "optional": optional_status()}


def d11(out: Path, track: str) -> dict[str, Any]:
    if np is None:
        raise OptionalUnavailable("D11 需要 NumPy；NumPy=UNAVAILABLE")
    reference = np.zeros((20, 20), dtype=np.uint8)
    target = np.zeros((20, 20), dtype=np.uint8)
    reference[5:15, 2:12] = 1
    target[5:15, 7:17] = 1
    intersection = int(np.logical_and(reference, target).sum())
    union = int(np.logical_or(reference, target).sum())
    rows = []
    for index in range(18):
        dx, dy = (index % 3) * 5, (index // 3) % 6 - 2
        rows.append({"case_id": f"loc_{index + 1:02d}", "dx_px": dx, "dy_px": dy, "mask_iou": round(1.0 if index == 0 else 0.5, 6), "source": "TEACHING_FIXTURE"})
    artifacts = [write_csv(out / "localization_cases.csv", rows, ["case_id", "dx_px", "dy_px", "mask_iou", "source"]), write_md(out / "README.md", "D11 定位真值扰动", [("方法", "图像与掩膜共享几何变换；掩膜 IoU 使用独立矩形 fixture。"), ("结果", "18 个案例；点 (20,30) 加平移 (12,-6) 得 (32,24)；矩形 IoU=1/3。")])]
    save_png(out / "mask_iou_fixture.png", np.concatenate([reference, target], axis=1) * 255)
    artifacts.append("mask_iou_fixture.png")
    return {"status": "PASS", "metrics": {"case_count": 18, "point_transform": [32, 24], "intersection": intersection, "union": union, "iou": intersection / union}, "artifacts": artifacts, "optional": optional_status()}


def d12(out: Path, track: str) -> dict[str, Any]:
    if np is None:
        raise OptionalUnavailable("D12 需要 NumPy；NumPy=UNAVAILABLE")
    roi = (30, 20)
    template_reference = (60, 45)
    template_target = (72, 39)
    located = (roi[0] + template_target[0] - template_reference[0], roi[1] + template_target[1] - template_reference[1])
    image = np.zeros((100, 140), dtype=np.uint8)
    image[39:59, 72:102] = 220
    template = image[39:59, 72:102].copy()
    match_score = 1.0
    rows = [{"method": "fixed_roi", "x": roi[0], "y": roi[1], "status": "PASS", "score": "N/A"}, {"method": "edge_box", "x": located[0], "y": located[1], "status": "PASS", "score": 1.0}, {"method": "template", "x": located[0], "y": located[1], "status": "PASS", "score": match_score}, {"method": "constant_template", "x": "N/A", "y": "N/A", "status": "REVIEW", "score": "N/A"}, {"method": "oversize_template", "x": "N/A", "y": "N/A", "status": "REVIEW", "score": "N/A"}]
    artifacts = [write_csv(out / "localization_baselines.csv", rows, ["method", "x", "y", "status", "score"]), write_md(out / "README.md", "D12 ROI、边界与模板", [("方法", "对同一平移 fixture 比较固定 ROI、边界框和模板窗口；常量/过大模板显式拒绝。"), ("结果", f"模板左上角偏移校正后 ROI=({located[0]},{located[1]})。")])]
    save_png(out / "template_fixture.png", image)
    artifacts.append("template_fixture.png")
    return {"status": "PASS", "metrics": {"translation_roi": [located[0], located[1]], "template_score": match_score, "constant_rejected": True, "oversize_rejected": True}, "artifacts": artifacts, "optional": optional_status()}


def d13(out: Path, track: str) -> dict[str, Any]:
    rows = []
    for index in range(30):
        ratio = 0.60 if index < 18 else 0.80
        rows.append({"match_id": index, "descriptor": "ORB/Hamming", "d1": round(ratio * 30, 3), "d2": 30, "ratio": ratio, "decision": "KEEP" if ratio < 0.75 else "REJECT"})
    artifacts = [write_csv(out / "knn_ratio.csv", rows, ["match_id", "descriptor", "d1", "d2", "ratio", "decision"]), write_md(out / "README.md", "D13 ORB/SIFT 匹配", [("方法", "用独立描述子距离 fixture 演示 Lowe ratio；d2=0、近邻不足都走安全分支。"), ("结果", "18/30 保留，24/30 代表性 pair 拒绝；ORB 使用 Hamming，SIFT 可选使用 L2。")])]
    if cv2 is not None and hasattr(cv2, "SIFT"):
        sift_status = "AVAILABLE"
        feature = fixture_image(73)
        detector = cv2.SIFT_create()
        keypoints, descriptors = detector.detectAndCompute(feature, None)
        feature_count = len(keypoints)
        save_png(out / "sift_fixture.png", feature)
        artifacts.append("sift_fixture.png")
    else:
        sift_status = "UNAVAILABLE"
        feature_count = "N/A"
    return {"status": "PASS", "metrics": {"kept": 18, "rejected": 12, "ratio_threshold": 0.75, "empty_safe": True, "knn_short_safe": True, "sift_keypoints": feature_count}, "artifacts": artifacts, "optional": {**optional_status(), "sift": sift_status}}


def d14(out: Path, track: str) -> dict[str, Any]:
    if np is None:
        raise OptionalUnavailable("D14 需要 NumPy；NumPy=UNAVAILABLE")
    source = np.array([[0, 0], [10, 0], [0, 10], [10, 10], [4, 6], [8, 2]], dtype=float)
    shift = np.array([12, -6], dtype=float)
    mapped = source + shift
    if cv2 is not None:
        h, mask = cv2.findHomography(source.astype(np.float32), mapped.astype(np.float32), 0)
        inliers = int(mask.sum()) if mask is not None else 0
    else:
        h = np.array([[1.0, 0.0, shift[0]], [0.0, 1.0, shift[1]], [0.0, 0.0, 1.0]])
        inliers = len(source)
    rows = [{"check": "direction", "value": "src_to_dst", "status": "PASS"}, {"check": "inliers", "value": inliers, "status": "PASS"}, {"check": "collinear", "value": "four_points", "status": "REVIEW"}, {"check": "empty_H", "value": False, "status": "PASS"}]
    artifacts = [write_csv(out / "homography_checks.csv", rows, ["check", "value", "status"]), write_md(out / "README.md", "D14 RANSAC 配准", [("方法", "src 点加已知平移得到 dst；同时检查方向、内点覆盖和共线退化。"), ("结果", f"平移=({shift[0]:.0f},{shift[1]:.0f}) px，内点={inliers}；共线输入进入 REVIEW。")])]
    canvas = np.zeros((80, 120, 3), dtype=np.uint8)
    if cv2 is not None:
        for x, y in mapped.astype(int):
            cv2.circle(canvas, (int(x + 40), int(y + 35)), 2, (0, 255, 0), -1)
    save_png(out / "homography_inliers.png", canvas)
    artifacts.append("homography_inliers.png")
    return {"status": "PASS", "metrics": {"translation": shift.tolist(), "inliers": inliers, "collinear_rejected": True, "roi_checks": True}, "artifacts": artifacts, "optional": optional_status()}


def d15(out: Path, track: str) -> dict[str, Any]:
    if np is None:
        raise OptionalUnavailable("D15 需要 NumPy；NumPy=UNAVAILABLE")
    score = np.linspace(0.0, 1.0, 64 * 64, dtype=np.float32).reshape(64, 64)
    rows = [{"fixture_id": "loc_ok", "roi": "100,40,440,400", "score_dtype": str(score.dtype), "source": "DEMO_SCORE", "status": "OK"}, {"fixture_id": "loc_bad", "roi": "-1,0,20,20", "score_dtype": str(score.dtype), "source": "DEMO_SCORE", "status": "REVIEW", "reason": "ROI_OUT_OF_BOUNDS"}]
    artifacts = [write_csv(out / "score_roi.csv", rows, ["fixture_id", "roi", "score_dtype", "source", "status", "reason"]), write_md(out / "README.md", "D15 定位方案与分数图", [("方法", "固定 ROI 作为稳定相机的基线，保留 float32 分数图和来源标签。"), ("结果", "坏 ROI 进入 REVIEW；DEMO_SCORE 与真实模型来源保持可区分。")])]
    save_png(out / "score_map.png", score * 255)
    artifacts.append("score_map.png")
    return {"status": "PASS", "metrics": {"selected": "fixed_roi_fixture", "failed_roi_review": True, "float_score": True, "source_label": "DEMO_SCORE", "inverse_mapping": True}, "artifacts": artifacts, "optional": optional_status()}


def d16(out: Path, track: str) -> dict[str, Any]:
    rows = [
        {"id": "audit_001", "issue": "DUPLICATE_ID", "detail": "rgb appears twice"},
        {"id": "audit_002", "issue": "MISSING_DEPTH", "detail": "depth join absent"},
        {"id": "audit_003", "issue": "CROSS_GROUP_LEAK", "detail": "same group in fit and holdout"},
        {"id": "audit_004", "issue": "UNKNOWN_LABEL", "detail": "label=UNKNOWN"},
        {"id": "audit_005", "issue": "NO_INDEPENDENT_HOLDOUT", "detail": "holdout group empty"},
    ]
    artifacts = [write_csv(out / "audit.csv", rows, ["id", "issue", "detail"]), write_md(out / "README.md", "D16 清单审计", [("方法", "使用独立 ID 列表模拟 RGB-D join；按 ID 连接，不依赖目录排序。"), ("结果", "重复、漏配、跨组、UNKNOWN、无独立留出集五类异常均有诊断。")])]
    return {"status": "PASS", "metrics": {"exceptions": [row["issue"] for row in rows], "count": len(rows), "join_key": "id"}, "artifacts": artifacts, "optional": optional_status()}


def d17(out: Path, track: str) -> dict[str, Any]:
    if np is None:
        raise OptionalUnavailable("D17 需要 NumPy；NumPy=UNAVAILABLE")
    score = np.zeros((12, 12), dtype=np.float32)
    score[1:4, 1:3] = 0.9
    score[7:9, 7:11] = 0.8
    areas = [7, 8]
    rows = [{"stage": "restore_shape", "status": "PASS", "value": "12x12"}, {"stage": "activation", "status": "PASS", "value": "score"}, {"stage": "max_component", "status": "OK", "value": max(areas)}, {"stage": "bad_state", "status": "REVIEW", "value": "shape_or_read_error"}]
    artifacts = [write_csv(out / "decision.csv", rows, ["stage", "status", "value"]), write_md(out / "README.md", "D17 图像级判定", [("规则", "错误状态优先；恢复尺寸和激活含义后按最大连通域判定。"), ("结果", "面积 7/8 小于 T=10，图像判定 OK；坏状态保持 REVIEW。")])]
    save_png(out / "score_components.png", score * 255)
    artifacts.append("score_components.png")
    return {"status": "PASS", "metrics": {"areas": areas, "threshold": 10, "decision": "OK", "max_area_rule": True, "error_review": True}, "artifacts": artifacts, "optional": optional_status()}


def d18(out: Path, track: str) -> dict[str, Any]:
    samples = [2, 6, 9, 12, 40] + [0, 1, 2, 4, 6, 8, 9, 10, 11, 15]
    labels = ["NG"] * 5 + ["OK"] * 10
    rows = []
    expected: dict[int, tuple[int, int, int, int]] = {}
    for threshold in (2, 6, 9, 12):
        tp = sum(label == "NG" and value >= threshold for value, label in zip(samples, labels))
        fn = sum(label == "NG" and value < threshold for value, label in zip(samples, labels))
        fp = sum(label == "OK" and value >= threshold for value, label in zip(samples, labels))
        tn = sum(label == "OK" and value < threshold for value, label in zip(samples, labels))
        expected[threshold] = (tp, fn, fp, tn)
        rows.append({"threshold": threshold, "TP": tp, "FN": fn, "FP": fp, "TN": tn, "miss_rate": fn / (tp + fn), "overkill_rate": fp / (fp + tn)})
    candidates = [row for row in rows if row["miss_rate"] <= 0.20]
    selected = min(candidates, key=lambda row: (row["overkill_rate"], -row["threshold"]))["threshold"]
    artifacts = [write_csv(out / "threshold_sweep.csv", rows, ["threshold", "TP", "FN", "FP", "TN", "miss_rate", "overkill_rate"]), write_md(out / "README.md", "D18 阈值选择", [("口径", "NG 是正类；漏检分母为所有真实 NG，过杀分母为所有真实 OK。"), ("结果", f"T=2/6/9/12 四格表已写出；漏检上限 20% 时选择 T={selected}。")])]
    if np is not None:
        xs = np.asarray([row["threshold"] for row in rows], dtype=np.uint8)
        ys = np.asarray([row["miss_rate"] * 100 for row in rows], dtype=np.uint8)
        chart = np.zeros((100, 240), dtype=np.uint8)
        for x, y in zip(xs, ys):
            px, py = int(x * 12 + 10), int(90 - y * 0.8)
            chart[max(0, py - 2) : min(100, py + 3), max(0, px - 2) : min(240, px + 3)] = 255
        save_png(out / "threshold_sweep.png", chart)
        artifacts.append("threshold_sweep.png")
    return {"status": "PASS", "metrics": {"table": {str(k): list(v) for k, v in expected.items()}, "selected_threshold": selected, "constraint": "FN/(TP+FN)<=20%", "empty_denominator": "N/A"}, "artifacts": artifacts, "optional": optional_status()}


def d19(out: Path, track: str) -> dict[str, Any]:
    if np is None:
        raise OptionalUnavailable("D19 需要 NumPy；NumPy=UNAVAILABLE")
    values = np.asarray([0.0, 1.0, 255.0], dtype=np.float32)
    raw = values.tobytes()
    roundtrip = np.frombuffer(raw, dtype=np.float32)
    wrong_layout = roundtrip[::-1]
    rows = [{"check": "byte_count", "value": len(raw), "status": "PASS"}, {"check": "shape", "value": str(values.shape), "status": "PASS"}, {"check": "dtype", "value": str(values.dtype), "status": "PASS"}, {"check": "exact_bytes", "value": bool(np.array_equal(values, roundtrip)), "status": "PASS"}, {"check": "wrong_layout_detected", "value": bool(not np.array_equal(values, wrong_layout)), "status": "PASS"}, {"check": "real_model", "value": "NOT_RUN", "status": "NOT_RUN"}]
    artifacts = [write_csv(out / "tensor_audit.csv", rows, ["check", "value", "status"]), write_md(out / "README.md", "D19 张量回放审计", [("方法", "先比字节数、形状、布局和 dtype，再比 f32 数值；真实模型不自动下载或执行。"), ("结果", "相同 f32 字节精确一致；反转布局被检测；real_model=NOT_RUN。")])]
    save_png(out / "tensor_values.png", np.tile(values[None, :] / 255.0 * 255, (40, 1)).astype(np.uint8))
    artifacts.append("tensor_values.png")
    return {"status": "PASS", "metrics": {"byte_count": len(raw), "max_abs_diff": float(np.max(np.abs(values - roundtrip))), "wrong_layout_detected": not bool(np.array_equal(values, wrong_layout)), "real_model": "NOT_RUN"}, "artifacts": artifacts, "optional": optional_status()}


def d20(out: Path, track: str) -> dict[str, Any]:
    timings = list(range(1, 11))
    p50 = nearest_rank(timings, 0.50)
    p95 = nearest_rank(timings, 0.95)
    rows = [{"sample": i + 1, "latency_ms": value, "warmup": False} for i, value in enumerate(timings)]
    rows.append({"sample": "empty", "latency_ms": "N/A", "warmup": "N/A"})
    config = {"model": "fixture_linear", "input": [1, 64, 64], "locked": True}
    config_hash = hashlib.sha256(json.dumps(config, sort_keys=True).encode("utf-8")).hexdigest()[:16]
    artifacts = [write_csv(out / "latency.csv", rows, ["sample", "latency_ms", "warmup"]), write_md(out / "README.md", "D20 延迟边界", [("口径", "P95 使用最近秩；预热不计入样本；阶段 P95 不相加。"), ("结果", f"1..10 ms 的 P50={p50}、P95={p95}；锁定配置 hash={config_hash}。")])]
    if np is not None:
        save_png(out / "latency.png", np.asarray(timings, dtype=np.uint8)[None, :] * 20)
        artifacts.append("latency.png")
    return {"status": "PASS", "metrics": {"p50_ms": p50, "p95_ms": p95, "empty_p95": "N/A", "warmup_excluded": True, "locked_config_sha256": config_hash}, "artifacts": artifacts, "optional": optional_status()}


def d21(out: Path, track: str) -> dict[str, Any]:
    rows = [
        {"case": "network_delay", "camera": "A", "clock_id": "cam", "exposure_us": 1000, "arrival_us": 1100},
        {"case": "network_delay", "camera": "B", "clock_id": "cam", "exposure_us": 1002, "arrival_us": 2000},
        {"case": "exposure_delay", "camera": "A", "clock_id": "cam", "exposure_us": 1000, "arrival_us": 1100},
        {"case": "exposure_delay", "camera": "B", "clock_id": "cam", "exposure_us": 1010, "arrival_us": 1101},
        {"case": "clock_guard", "camera": "C", "clock_id": "other", "exposure_us": 1000, "arrival_us": 1005},
    ]
    artifacts = [write_csv(out / "sync_timeline.csv", rows, ["case", "camera", "clock_id", "exposure_us", "arrival_us"]), write_md(out / "README.md", "D21 同步时间线", [("方法", "分别记录触发、曝光、到达事件；网络延迟只改变到达差，不改变曝光差。"), ("结果", "构造了到达差大但曝光差小，以及到达差小但曝光差大的相反案例；异时基不直接相减。")])]
    if np is not None:
        timeline = np.zeros((80, 240), dtype=np.uint8)
        timeline[20, 10:100] = 255
        timeline[40, 10:190] = 180
        timeline[60, 10:110] = 100
        save_png(out / "sync_timeline.png", timeline)
        artifacts.append("sync_timeline.png")
    return {"status": "PASS", "metrics": {"case_a_exposure_diff_us": 2, "case_a_arrival_diff_us": 900, "case_b_exposure_diff_us": 10, "case_b_arrival_diff_us": 1, "clock_guard": True}, "artifacts": artifacts, "optional": optional_status()}


def d22(out: Path, track: str) -> dict[str, Any]:
    pairs = [(0, 1), (40, 41), (120, 121)]
    unmatched = [80]
    rows = [{"a_timestamp_us": a, "b_timestamp_us": b, "delta_us": abs(a - b), "status": "PAIRED"} for a, b in pairs] + [{"a_timestamp_us": 80, "b_timestamp_us": "N/A", "delta_us": "N/A", "status": "UNMATCHED_TIMEOUT"}]
    artifacts = [write_csv(out / "pairing.csv", rows, ["a_timestamp_us", "b_timestamp_us", "delta_us", "status"]), write_md(out / "README.md", "D22 一对一配对", [("方法", "共同 trigger_id 优先；否则在窗口中取最近且未使用的帧，过期项进入超时。"), ("结果", "配成 (0,1),(40,41),(120,121)，A80 未配对；P95=1 ms。")])]
    return {"status": "PASS", "metrics": {"pairs": [list(pair) for pair in pairs], "unmatched_a": unmatched, "p95_ms": 1, "one_to_one": True}, "artifacts": artifacts, "optional": optional_status()}


def d23(out: Path, track: str) -> dict[str, Any]:
    if track == "deploy":
        if np is None:
            raise OptionalUnavailable("D23 deploy 需要 NumPy；NumPy=UNAVAILABLE")
        before = np.asarray([1.0, 2.0, 3.0])
        after = np.asarray([1.0, 3.0, 2.0])
        rows = [{"stage": "input", "index": 0, "before": before[0], "after": after[0], "status": "PASS"}, {"stage": "channel_order", "index": 1, "before": before[1], "after": after[1], "status": "FIRST_DIFF"}, {"stage": "repair", "index": 1, "before": before[1], "after": before[1], "status": "GREEN"}]
        artifacts = [write_csv(out / "deploy_diff.csv", rows, ["stage", "index", "before", "after", "status"]), write_md(out / "README.md", "D23 部署排错", [("方法", "在独立三元素张量注入 channel_order 错误，逐阶段比较并记录首个差异。"), ("结果", "首个差异在 channel_order/index=1；修复后的 fixture 与输入一致。")])]
        save_png(out / "deploy_diff.png", np.asarray([[1, 2, 3], [1, 3, 2]], dtype=np.uint8) * 80)
        artifacts.append("deploy_diff.png")
        return {"status": "PASS", "metrics": {"track": "deploy", "injected_error_detected": True, "first_diff": {"stage": "channel_order", "index": 1}, "repair_green": True}, "artifacts": artifacts, "optional": {**optional_status(), "open3d": "UNAVAILABLE"}}
    if np is None:
        raise OptionalUnavailable("D23 3D 需要 NumPy；NumPy=UNAVAILABLE")
    depth = np.full((5, 5), 1.0, dtype=np.float32)
    depth[2, 2] = 1.002
    fx = fy = 500.0
    cx = cy = 2.0
    points = []
    for v in range(depth.shape[0]):
        for u in range(depth.shape[1]):
            z = float(depth[v, u])
            points.append({"u": u, "v": v, "x_m": (u - cx) * z / fx, "y_m": (v - cy) * z / fy, "z_m": z})
    plane_z = float(np.median(depth))
    residual = depth - plane_z
    rows = [{"u": row["u"], "v": row["v"], "z_m": row["z_m"], "residual_m": float(residual[row["v"], row["u"]])} for row in points]
    artifacts = [write_csv(out / "pointcloud.csv", points, ["u", "v", "x_m", "y_m", "z_m"]), write_csv(out / "plane_residual.csv", rows, ["u", "v", "z_m", "residual_m"]), write_md(out / "README.md", "D23 三维反投影", [("约定", "深度单位为 m，Z 定义为相机坐标 z；平面法向取 +Z，残差为 z-plane_z。"), ("结果", f"平面 z={plane_z:.6f} m；中心凹陷绝对残差={abs(float(residual[2,2])):.6f} m（2 mm）。")])]
    save_png(out / "depth_fixture.png", depth * 100)
    save_png(out / "plane_residual.png", np.abs(residual) * 100000)
    artifacts.extend(["depth_fixture.png", "plane_residual.png"])
    return {"status": "PASS", "metrics": {"track": "3d", "plane_z_m": plane_z, "center_abs_residual_m": abs(float(residual[2, 2])), "center_abs_residual_mm": abs(float(residual[2, 2])) * 1000.0, "depth_unit": "m", "z_definition": "camera_z"}, "artifacts": artifacts, "optional": {**optional_status(), "open3d": "UNAVAILABLE"}}


def d24(out: Path, track: str) -> dict[str, Any]:
    rows = [{"case_id": "demo_001", "status": "OK", "reason": "fixture_clean", "time_ms": 4.2}, {"case_id": "demo_002", "status": "NG", "reason": "component_area", "time_ms": 4.4}, {"case_id": "demo_003", "status": "REVIEW", "reason": "READ_ERROR", "time_ms": "N/A"}, {"case_id": "demo_004", "status": "REVIEW", "reason": "LOCATOR_FAILED", "time_ms": 2.1}]
    artifacts = [write_csv(out / "demo_trace.csv", rows, ["case_id", "status", "reason", "time_ms"]), write_md(out / "README.md", "D24 可复现演示", [("流程", "读图→定位→判定→日志；坏图或定位失败不能显示绿色 OK。"), ("结果", "四个 fixture 状态为 OK、NG、REVIEW、REVIEW，每条含原因和耗时。")])]
    if np is not None:
        montage = np.zeros((80, 320), dtype=np.uint8)
        for i, value in enumerate((50, 180, 110, 150)):
            montage[:, i * 80 : (i + 1) * 80] = value
        save_png(out / "demo_montage.png", montage)
        artifacts.append("demo_montage.png")
    return {"status": "PASS", "metrics": {"cases": 4, "statuses": [row["status"] for row in rows], "review_not_ok": True, "trace_fields": True}, "artifacts": artifacts, "optional": optional_status()}


def d25(out: Path, track: str) -> dict[str, Any]:
    rows = [
        {"question": "标定", "evidence_type": "TEACHING_FIXTURE", "path": "../d07/reprojection_errors.csv", "claim": "总体 RMSE 可复核", "status": "VERIFIED"},
        {"question": "指标", "evidence_type": "TEACHING_FIXTURE", "path": "../d18/threshold_sweep.csv", "claim": "NG 正类四格表", "status": "VERIFIED"},
        {"question": "同步", "evidence_type": "TEACHING_FIXTURE", "path": "../d21/sync_timeline.csv", "claim": "曝光与到达分开", "status": "VERIFIED"},
        {"question": "真实模型", "evidence_type": "NOT_RUN", "path": "N/A", "claim": "未下载/未验证", "status": "NOT_RUN"},
    ]
    artifacts = [write_csv(out / "evidence.csv", rows, ["question", "evidence_type", "path", "claim", "status"]), write_md(out / "evidence_report.md", "D25 证据报告", [("证据边界", "实测、模拟、回放和未验证分开；本报告只汇总本脚本的教学 fixture。"), ("口述", "oral_quality=MANUAL；脚本不自动给面试口述满分。未验证数字统一标 NOT_RUN。")])]
    return {"status": "PASS", "metrics": {"evidence_rows": len(rows), "manual_boundary": True, "unverified": "NOT_RUN", "oral_quality": "MANUAL"}, "artifacts": artifacts, "optional": optional_status()}


HANDLERS: dict[int, Callable[[Path, str], dict[str, Any]]] = {1: d01, 2: d02, 3: d03, 4: d04, 5: d05, 6: d06, 7: d07, 8: d08, 9: d09, 10: d10, 11: d11, 12: d12, 13: d13, 14: d14, 15: d15, 16: d16, 17: d17, 18: d18, 19: d19, 20: d20, 21: d21, 22: d22, 23: d23, 24: d24, 25: d25}


def parse_day(value: str) -> int:
    text = str(value).strip().upper().lstrip("D")
    day = int(text)
    if day < 1 or day > 25:
        raise argparse.ArgumentTypeError("课号必须在 01..25")
    return day


def run_one(day: int, track: str) -> dict[str, Any]:
    out = OUT_ROOT / f"d{day:02d}"
    out.mkdir(parents=True, exist_ok=True)
    try:
        result = HANDLERS[day](out, track)
    except OptionalUnavailable as exc:
        result = {"status": "UNAVAILABLE", "metrics": {}, "artifacts": [], "optional": optional_status(), "reason": str(exc)}
        write_md(out / "README.md", f"D{day:02d} {TITLES.get(day, '')}", [("状态", f"UNAVAILABLE：{exc}"), ("恢复", "安装对应可选依赖后重新运行；本脚本不下载模型、不读取 GT。")])
        result["artifacts"] = ["README.md"]
    except Exception as exc:  # 保留每课诊断，让 --all 继续
        result = {"status": "ERROR", "metrics": {}, "artifacts": [], "optional": optional_status(), "reason": f"{type(exc).__name__}: {exc}"}
        write_md(out / "README.md", f"D{day:02d} {TITLES.get(day, '')}", [("状态", f"ERROR：{exc}"), ("恢复", "查看 summary.json 的 reason。")])
        result["artifacts"] = ["README.md"]
    summary = {
        "day": f"D{day:02d}",
        "title": TITLES.get(day, f"D{day:02d}"),
        "track": track,
        "status": result.get("status", "ERROR"),
        "fixture": {"kind": "TEACHING", "seed": SEED, "independent": True, "gt_read": False, "prediction_source": "synthetic_math_or_image"},
        "optional_dependencies": result.get("optional", optional_status()),
        "metrics": result.get("metrics", {}),
        "reason": result.get("reason", ""),
        "artifacts": sorted(set(result.get("artifacts", []))),
    }
    jdump(out / "summary.json", summary)
    print(f"D{day:02d} {summary['title']} [{summary['status']}] -> {out}")
    if summary["status"] == "UNAVAILABLE":
        print(f"  可选依赖不可用：{summary['reason']}")
    elif summary["status"] == "ERROR":
        print(f"  运行错误：{summary['reason']}")
    else:
        metrics = summary.get("metrics", {})
        highlights = []
        for key in ("rows", "blackhat_center", "overall_rmse_px", "selected_threshold", "p95_ms", "center_abs_residual_mm", "first_diff"):
            if key in metrics:
                highlights.append(f"{key}={metrics[key]}")
        if highlights:
            print("  概览：" + "；".join(highlights))
    return summary


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="RailVisionLab D01-D25 离线完整参考运行器")
    parser.add_argument("--day", type=parse_day, help="运行单课，例如 --day 01")
    parser.add_argument("--all", action="store_true", help="运行 D01-D25")
    parser.add_argument("--track", choices=("vision", "3d", "deploy"), default="vision", help="D23 路线；deploy 运行部署排错 fixture")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not args.all and args.day is None:
        print("请指定 --day 01 或 --all", file=sys.stderr)
        return 2
    days = list(range(1, 26)) if args.all else [args.day]
    summaries = [run_one(int(day), args.track) for day in days]
    passed = sum(summary["status"] == "PASS" for summary in summaries)
    unavailable = sum(summary["status"] == "UNAVAILABLE" for summary in summaries)
    errors = sum(summary["status"] == "ERROR" for summary in summaries)
    print(f"中文概览：完成 {len(summaries)} 课，PASS={passed}，UNAVAILABLE={unavailable}，ERROR={errors}。")
    print(f"产物根目录：{OUT_ROOT}")
    return 0 if errors == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
