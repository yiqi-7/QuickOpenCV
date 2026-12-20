#!/usr/bin/env python3
"""D23 三维测量路线：RGB-D 反投影、局部平面残差与缺陷报告。

运行：
    python lessons/d23/solution/solution.py
    python lessons/d23/solution/solution.py --output runs/solutions/d23

只用 Python 标准库。程序构造一个带 2 mm 凹陷的教学深度图，执行：
1. Z=d/scale, X=(u-cx)Z/fx, Y=(v-cy)Z/fy；
2. 用凹陷外的点拟合参考平面；
3. 计算有符号点面距离并输出 residual.png、surface.json、rail.ply。

数字均标为 DEMO/FIXTURE/TEACHING；真实深度相机和产线测量为 NOT_RUN。
"""

from __future__ import annotations

import argparse
import json
import math
import struct
import zlib
from pathlib import Path
from statistics import mean
from typing import Iterable, Sequence


class Point3D:
    __slots__ = ("x", "y", "z", "u", "v", "depth")

    def __init__(self, x: float, y: float, z: float, u: int, v: int, depth: int):
        self.x, self.y, self.z, self.u, self.v, self.depth = x, y, z, u, v, depth

    def as_dict(self) -> dict[str, float | int]:
        return {"u": self.u, "v": self.v, "depth_raw": self.depth, "x_m": self.x, "y_m": self.y, "z_m": self.z}


def repository_root() -> Path:
    here = Path(__file__).resolve()
    return here.parents[3] if len(here.parents) > 3 else Path.cwd()


def backproject(depth: Sequence[Sequence[int]], scale: float, fx: float, fy: float, cx: float, cy: float, invalid: int = 0) -> list[Point3D]:
    """把深度原始值转换到相机坐标系；无效值不生成 (0,0,0) 原点簇。"""
    if scale <= 0 or fx <= 0 or fy <= 0:
        raise ValueError("scale/fx/fy 必须为正")
    points: list[Point3D] = []
    for v, row in enumerate(depth):
        for u, raw in enumerate(row):
            if raw == invalid or raw < 0:
                continue
            z = float(raw) / scale
            x = (u - cx) * z / fx
            y = (v - cy) * z / fy
            points.append(Point3D(x, y, z, u, v, int(raw)))
    return points


def _solve_3x3(matrix: list[list[float]], vector: list[float]) -> tuple[float, float, float]:
    """高斯消元解 3x3；课程示例使用小而确定的正规方程。"""
    a = [row[:] + [vector[i]] for i, row in enumerate(matrix)]
    for col in range(3):
        pivot = max(range(col, 3), key=lambda row: abs(a[row][col]))
        if abs(a[pivot][col]) < 1e-12:
            raise ValueError("参考平面拟合矩阵奇异")
        a[col], a[pivot] = a[pivot], a[col]
        divisor = a[col][col]
        for j in range(col, 4):
            a[col][j] /= divisor
        for row in range(3):
            if row == col:
                continue
            factor = a[row][col]
            for j in range(col, 4):
                a[row][j] -= factor * a[col][j]
    return a[0][3], a[1][3], a[2][3]


def fit_plane(points: Sequence[Point3D]) -> tuple[float, float, float, float]:
    """最小二乘拟合 z = p*x + q*y + r，并返回 ax+by+cz+d=0。"""
    if len(points) < 3:
        raise ValueError("至少需要 3 个有效点拟合平面")
    # 设计矩阵 [x,y,1]，目标 z。
    ata = [[0.0] * 3 for _ in range(3)]
    atz = [0.0] * 3
    for p in points:
        row = [p.x, p.y, 1.0]
        for i in range(3):
            atz[i] += row[i] * p.z
            for j in range(3):
                ata[i][j] += row[i] * row[j]
    px, py, r = _solve_3x3(ata, atz)
    # z - px*x - py*y - r = 0，法向量朝 +Z。
    return -px, -py, 1.0, -r


def plane_residual(points: Iterable[Point3D], plane: tuple[float, float, float, float]) -> dict[tuple[int, int], float]:
    """计算有符号点面距离（单位 m）。"""
    a, b, c, d = plane
    norm = math.sqrt(a * a + b * b + c * c)
    if norm == 0:
        raise ValueError("平面法向量不能为零")
    return {(p.u, p.v): (a * p.x + b * p.y + c * p.z + d) / norm for p in points}


def _png_chunk(kind: bytes, payload: bytes) -> bytes:
    return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)


def write_gray_png(path: Path, values: Sequence[Sequence[float]], max_abs: float) -> None:
    height = len(values)
    width = len(values[0]) if height else 0
    raw_rows: list[bytes] = []
    denominator = max(max_abs, 1e-12)
    for row in values:
        pixels = bytearray()
        for value in row:
            # 灰色中心是 128，正残差偏白，负残差偏黑。
            scaled = int(round(128 + 120 * max(-1.0, min(1.0, value / denominator))))
            pixels.extend((scaled, scaled, scaled))
        raw_rows.append(b"\x00" + bytes(pixels))
    payload = b"".join(raw_rows)
    png = b"\x89PNG\r\n\x1a\n"
    png += _png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    png += _png_chunk(b"IDAT", zlib.compress(payload, 9))
    png += _png_chunk(b"IEND", b"")
    path.write_bytes(png)


def write_ply(path: Path, points: Sequence[Point3D], residuals: dict[tuple[int, int], float]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        handle.write("ply\nformat ascii 1.0\n")
        handle.write(f"element vertex {len(points)}\n")
        handle.write("property float x\nproperty float y\nproperty float z\nproperty float residual_m\nend_header\n")
        for p in points:
            handle.write(f"{p.x:.9f} {p.y:.9f} {p.z:.9f} {residuals[(p.u, p.v)]:.9f}\n")


def synthetic_depth(width: int = 80, height: int = 60, scale: float = 1000.0) -> tuple[list[list[int]], dict[str, float]]:
    """生成略有倾斜的平面，在中心挖去 2 mm；边缘两像素用 0 表示无效。"""
    depth: list[list[int]] = []
    for v in range(height):
        row: list[int] = []
        for u in range(width):
            z_m = 1.000 + 0.00025 * (u - width / 2) / width + 0.00018 * (v - height / 2) / height
            in_defect = (u - width / 2) ** 2 + (v - height / 2) ** 2 <= 5.5 ** 2
            if in_defect:
                z_m -= 0.002
            row.append(0 if u < 2 or v < 2 else int(round(z_m * scale)))
        depth.append(row)
    return depth, {"defect_depth_m": 0.002, "width": width, "height": height}


def run(output: Path) -> dict[str, object]:
    output.mkdir(parents=True, exist_ok=True)
    width, height = 80, 60
    scale = 1000.0
    fx = fy = 500.0
    cx, cy = width / 2.0, height / 2.0
    depth, fixture_meta = synthetic_depth(width, height, scale)
    points = backproject(depth, scale, fx, fy, cx, cy)
    defect = {(u, v) for v in range(height) for u in range(width) if (u - cx) ** 2 + (v - cy) ** 2 <= 5.5 ** 2}
    plane_points = [p for p in points if (p.u, p.v) not in defect]
    plane = fit_plane(plane_points)
    residual_map = plane_residual(points, plane)
    residual_grid = [[residual_map.get((u, v), 0.0) for u in range(width)] for v in range(height)]
    defect_residuals = [residual_map[key] for key in defect if key in residual_map]
    background_residuals = [residual_map[(p.u, p.v)] for p in plane_points]
    center_key = (int(cx), int(cy))
    summary = {
        "label": "DEMO/FIXTURE/TEACHING",
        "units": {"depth_raw": "device units", "scale": "raw/m", "xyz": "m", "residual": "m"},
        "intrinsics": {"fx": fx, "fy": fy, "cx": cx, "cy": cy},
        "scale": scale,
        "invalid_depth": 0,
        "valid_point_count": len(points),
        "invalid_pixel_count": width * height - len(points),
        "plane_abc_d": [round(x, 12) for x in plane],
        "background_abs_residual_max_m": max(abs(x) for x in background_residuals),
        "defect_center_residual_m": residual_map.get(center_key),
        "defect_abs_residual_median": sorted(abs(x) for x in defect_residuals)[len(defect_residuals) // 2],
        "expected_defect_depth_m": fixture_meta["defect_depth_m"],
        "note": "合成平面与 2 mm 凹陷；真实深度相机/产线测量 NOT_RUN",
    }
    write_gray_png(output / "residual.png", residual_grid, max(abs(v) for v in residual_map.values()))
    write_ply(output / "rail.ply", points, residual_map)
    (output / "surface.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    (output / "teaching_notes.md").write_text(
        "# D23 结构光学习笔记（DEMO/FIXTURE/TEACHING）\n\n"
        "已知投影图案由投影器发送，深度相机观察图案在物体表面的位移；结合相机/投影器内参、外参和三角测量模型即可恢复深度。反光会产生饱和或虚假高亮，遮挡会让对应关系缺失，二者都应保留为无效/复核状态。\n\n"
        "本程序使用 `Z=d/scale`，并确认无效值 0 不会产生原点簇。参考平面排除了中心缺陷区域；对弯曲轨面，单块全局平面会把真实曲率误判成缺陷，工程上应使用局部曲面、分段基准或 CAD 先验。\n\n"
        "本次输出是合成数据，物理测量和精度验收均为 `NOT_RUN`。\n",
        encoding="utf-8",
    )
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="D23 RGB-D 反投影与平面残差教学演示")
    parser.add_argument("--output", type=Path, help="输出目录；默认仓库根/runs/solutions/d23")
    args = parser.parse_args()
    output = args.output or (repository_root() / "runs" / "solutions" / "d23")
    summary = run(output)
    print("D23 完成：已生成 residual.png、surface.json、rail.ply、teaching_notes.md")
    print(f"输出目录：{output}")
    print(
        "中文摘要：合成平面背景最大绝对残差 "
        f"{summary['background_abs_residual_max_m'] * 1000:.4f} mm；"
        f"中心凹陷有符号残差 {summary['defect_center_residual_m'] * 1000:.4f} mm；"
        "无效深度已过滤，真实相机测量 NOT_RUN。"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
