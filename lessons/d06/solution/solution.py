"""D06 教学源码：棋盘点生成与角点审计。

运行：
    python solution.py                 # 输出到 runs/solutions/d06/
    python solution.py --out demo/d06  # 指定输出目录

本例不依赖相机：用已知位姿投影六张合成棋盘视图，保存精确模拟角点，
并演示真实图像可使用的 findChessboardCorners/cornerSubPix 调用。
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
from typing import Iterable

import numpy as np

try:
    import cv2
except ImportError:  # 仍可生成 CSV/JSON；只有 PNG/真实检测不可用
    cv2 = None


def board_points(cols: int = 10, rows: int = 7, square_size: float = 20.0) -> np.ndarray:
    """生成内角点，顺序为行优先：第 r 行依次走 c 列。"""
    if cols < 2 or rows < 2 or square_size <= 0:
        raise ValueError("cols、rows 至少为 2，square_size 必须为正")
    inner_cols, inner_rows = cols - 1, rows - 1
    pts = [[c * square_size, r * square_size, 0.0]
           for r in range(inner_rows) for c in range(inner_cols)]
    return np.asarray(pts, dtype=np.float64)


def rodrigues(rvec: Iterable[float]) -> np.ndarray:
    """Rodrigues 公式，把旋转向量变为 3x3 旋转矩阵。"""
    r = np.asarray(list(rvec), dtype=float)
    theta = float(np.linalg.norm(r))
    if theta < 1e-12:
        return np.eye(3)
    k = r / theta
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) * math.cos(theta) + (1 - math.cos(theta)) * np.outer(k, k) + math.sin(theta) * K


def project(points: np.ndarray, K: np.ndarray, rvec: Iterable[float], tvec: Iterable[float]) -> np.ndarray:
    """无畸变针孔投影，返回 N x 2 像素坐标。"""
    cam = (rodrigues(rvec) @ points.T).T + np.asarray(tvec, dtype=float)
    if np.any(cam[:, 2] <= 0):
        raise ValueError("存在不在相机前方的点")
    uv = cam[:, :2] / cam[:, 2:3]
    return uv * np.diag(K)[:2] + K[:2, 2]


def detect_corners(image: np.ndarray, pattern_size: tuple[int, int] = (9, 6), refine: bool = True) -> dict:
    """从棋盘图检测并精化角点；返回 status/message/corners。"""
    if cv2 is None:
        return {"status": "unavailable", "message": "未安装 OpenCV，跳过真实图像检测", "corners": []}
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image
    ok, corners = cv2.findChessboardCorners(gray, pattern_size)
    if not ok:
        return {"status": "failed", "message": "findChessboardCorners 未找到完整棋盘", "corners": []}
    if refine:
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 1e-3)
        corners = cv2.cornerSubPix(gray, corners, (5, 5), (-1, -1), criteria)
    return {"status": "ok", "message": "检测并完成亚像素精化", "corners": corners.reshape(-1, 2).tolist()}


def audit_views(views: list[dict], expected_count: int, image_size: tuple[int, int]) -> list[dict]:
    """审计点数、编号顺序和图像覆盖；失败视图只记录失败，不伪造角点。"""
    width, height = image_size
    result = []
    for view in views:
        pts = np.asarray(view.get("corners", []), dtype=float).reshape(-1, 2)
        reasons = []
        if len(pts) != expected_count:
            reasons.append(f"点数={len(pts)}，期望={expected_count}")
        if len(pts):
            if np.any(pts[:, 0] < 0) or np.any(pts[:, 0] >= width) or np.any(pts[:, 1] < 0) or np.any(pts[:, 1] >= height):
                reasons.append("存在图像边界外点")
            center = pts.mean(axis=0)
            bbox = [float(pts[:, 0].min()), float(pts[:, 1].min()), float(pts[:, 0].max()), float(pts[:, 1].max())]
        else:
            center = np.array([math.nan, math.nan])
            bbox = [math.nan] * 4
        # 编号顺序审计：行优先时每行 x 单调、下一行 y 应增大。
        if len(pts) == expected_count:
            grid = pts.reshape(6, 9, 2)
            if np.any(np.diff(grid[:, :, 0], axis=1) <= 0):
                reasons.append("某行列方向不是递增")
            if np.any(np.diff(grid[:, :, 1], axis=0) <= 0):
                reasons.append("某列行方向不是递增")
        result.append({
            "id": view["id"],
            "status": "ok" if not reasons else "failed",
            "count": int(len(pts)),
            "center_x": float(center[0]), "center_y": float(center[1]),
            "bbox_x0": bbox[0], "bbox_y0": bbox[1], "bbox_x1": bbox[2], "bbox_y1": bbox[3],
            "reason": "; ".join(reasons),
        })
    return result


def draw_grid(path: Path, views: list[dict], image_size: tuple[int, int]) -> None:
    """绘制每个视图的角点覆盖图和关键编号。"""
    if cv2 is None:
        return
    width, height = image_size
    canvas = np.full((height, width, 3), 255, np.uint8)
    colors = [(40, 100, 220), (40, 170, 80), (200, 80, 40), (160, 60, 180), (30, 160, 180), (100, 100, 40)]
    for vi, view in enumerate(views):
        pts = np.asarray(view["corners"], dtype=float)
        color = colors[vi % len(colors)]
        for i, (x, y) in enumerate(pts):
            cv2.circle(canvas, (int(round(x)), int(round(y))), 3, color, -1)
            if i in (0, 8, 9, 53):
                cv2.putText(canvas, f"{view['id']}:{i}", (int(x) + 5, int(y) - 5), cv2.FONT_HERSHEY_SIMPLEX, .45, color, 1, cv2.LINE_AA)
    cv2.putText(canvas, "D06 corners: row-major index 0,8,9,53", (20, 32), cv2.FONT_HERSHEY_SIMPLEX, .7, (20, 20, 20), 2, cv2.LINE_AA)
    cv2.imwrite(str(path), canvas)


def main() -> None:
    parser = argparse.ArgumentParser(description="D06 棋盘内角点生成与覆盖审计")
    parser.add_argument("--out", type=Path, default=Path("runs/solutions/d06"), help="输出目录")
    args = parser.parse_args()
    out: Path = args.out
    out.mkdir(parents=True, exist_ok=True)

    cols, rows, square_size = 10, 7, 20.0
    image_size = (1280, 900)
    object_points = board_points(cols, rows, square_size)
    K = np.array([[820.0, 0, 640.0], [0, 810.0, 450.0], [0, 0, 1.0]])
    views = []
    # 多方向、不同距离，避免所有视图集中在图像中心。
    poses = [
        ([0.00, 0.00, 0.00], [-80.0, -55.0, 900.0]),
        ([0.08, -0.13, 0.04], [-20.0, -40.0, 820.0]),
        ([-0.12, 0.10, -0.06], [40.0, -30.0, 980.0]),
        ([0.18, 0.06, 0.10], [-65.0, 20.0, 1050.0]),
        ([-0.16, -0.10, 0.07], [30.0, 35.0, 880.0]),
        ([0.10, 0.16, -0.12], [75.0, 5.0, 1120.0]),
    ]
    for i, (rvec, tvec) in enumerate(poses, 1):
        corners = project(object_points, K, rvec, tvec)
        views.append({"id": f"view_{i:02d}", "corners": corners.tolist(), "source": "synthetic_exact"})

    audit = audit_views(views, len(object_points), image_size)
    with (out / "corners.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["view_id", "index", "object_x", "object_y", "object_z", "image_x", "image_y", "source"])
        for view in views:
            for i, (obj, img) in enumerate(zip(object_points, view["corners"])):
                writer.writerow([view["id"], i, *[f"{v:.6f}" for v in obj], *[f"{v:.6f}" for v in img], view["source"]])
    with (out / "views.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(audit[0].keys()))
        writer.writeheader(); writer.writerows(audit)
    draw_grid(out / "corners_grid.png", views, image_size)

    summary = {
        "lesson": "D06", "mode": "TEACHING/SYNTHETIC_EXACT", "board": {"cols": cols, "rows": rows, "inner_cols": cols - 1, "inner_rows": rows - 1, "square_size": square_size, "unit": "mm"},
        "image_size": list(image_size), "corner_count": int(len(object_points)),
        "last_object_point": object_points[-1].tolist(), "views": audit,
        "checks": {"all_views_ok": all(v["status"] == "ok" for v in audit), "ordering": "row-major (r*9+c)", "detection_note": "合成精确点与真实图像检测点分开保存"},
    }
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "README.md").write_text("# D06 运行说明\n\n`corners.csv` 保存物点与像点一一对应，`views.csv` 保存逐视图审计结果。棋盘 10×7 方格有 9×6=54 个内角点，20 mm 时最后一点是 (160,100,0) mm。`corners_grid.png` 标记了 0、8、9、53 号点。\n", encoding="utf-8")

    print("D06 棋盘角点教学运行完成")
    print(f"内角点：{len(object_points)}（9×6），最后一点：{tuple(object_points[-1].astype(int))} mm")
    print(f"视图审计：{sum(v['status'] == 'ok' for v in audit)}/{len(audit)} 通过；输出：{out}")


if __name__ == "__main__":
    main()
