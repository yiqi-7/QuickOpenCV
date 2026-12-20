"""D11 完整教学示例：几何扰动、ROI 变换与 IoU 评分。

本程序不读取课程外部数据，运行时会生成三类合成轨面图，并为每张图
制作六个可追溯案例：原样、平移、旋转、缩放、亮度变化和局部遮挡。
图像使用线性插值，二值 ROI 使用最近邻插值，避免掩膜出现灰色边缘。
默认产物写入仓库根目录的 runs/solutions/d11/。
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import cv2
import numpy as np

DAY = 11
IMAGE_SIZE = (320, 240)  # width, height


@dataclass
class Case:
    case_id: str
    source_id: str
    mode: str
    image: np.ndarray
    roi_mask: np.ndarray
    matrix: np.ndarray
    corners: np.ndarray
    valid: bool
    note: str


def output_root() -> Path:
    """Return runs/solutions/d11 independent of the process working directory."""
    return Path(__file__).resolve().parents[3] / "runs" / "solutions" / "d11"


def make_scene(kind: str, size: tuple[int, int] = IMAGE_SIZE) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Create one deterministic teaching scene, ROI mask and four ROI corners."""
    width, height = size
    yy, xx = np.mgrid[0:height, 0:width]
    base = (95 + 0.20 * xx + 0.12 * yy).astype(np.float32)
    if kind == "rich":
        texture = 25 * np.sin(xx / 7.0) + 18 * np.cos(yy / 11.0)
        for cx, cy, radius in [(50, 42, 8), (120, 90, 11), (205, 62, 7), (270, 170, 12)]:
            base += 80 * np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * radius**2))
    elif kind == "repeat":
        texture = 30 * (((xx // 16 + yy // 12) % 2) * 2 - 1)
    else:  # weak texture: a gentle ramp with only a few stable marks
        texture = 6 * np.sin(xx / 30.0) + 4 * np.cos(yy / 26.0)
    gray = np.clip(base + texture, 0, 255).astype(np.uint8)
    image = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)

    # Four rail-like lines make the synthetic scene visually inspectable.
    cv2.line(image, (22, 185), (300, 125), (38, 38, 38), 3)
    cv2.line(image, (25, 215), (305, 155), (48, 48, 48), 3)
    for x in range(35, 300, 32):
        cv2.line(image, (x, 180 - (x - 22) // 5), (x + 4, 214 - (x - 25) // 5), (150, 150, 150), 1)
    cv2.putText(image, kind, (12, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (230, 230, 230), 2, cv2.LINE_AA)

    corners = np.array([[70, 70], [155, 70], [155, 125], [70, 125]], dtype=np.float32)
    roi_mask = np.zeros((height, width), dtype=np.uint8)
    cv2.fillPoly(roi_mask, [corners.astype(np.int32)], 255)
    cv2.polylines(image, [corners.astype(np.int32)], True, (0, 220, 0), 2)
    return image, roi_mask, corners


def affine_points(points: np.ndarray, matrix: np.ndarray) -> np.ndarray:
    """Apply a 2x3 affine matrix to Nx2 points in forward (source->target) direction."""
    homogeneous = np.c_[points.astype(np.float32), np.ones(len(points), dtype=np.float32)]
    return (homogeneous @ matrix.T).astype(np.float32)


def transform_roi(
    image: np.ndarray,
    roi_mask: np.ndarray,
    matrix: np.ndarray,
    *,
    size: tuple[int, int] = IMAGE_SIZE,
) -> tuple[np.ndarray, np.ndarray]:
    """Warp image with linear interpolation and ROI mask with nearest-neighbour."""
    transformed_image = cv2.warpAffine(
        image, matrix, size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0
    )
    transformed_mask = cv2.warpAffine(
        roi_mask, matrix, size, flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0
    )
    transformed_mask = np.where(transformed_mask > 127, 255, 0).astype(np.uint8)
    return transformed_image, transformed_mask


def mask_iou(mask_a: np.ndarray, mask_b: np.ndarray) -> float:
    """Compute IoU for two equal-size binary masks; an empty union is reported as 1."""
    if mask_a.shape != mask_b.shape:
        raise ValueError(f"mask 尺寸不一致: {mask_a.shape} vs {mask_b.shape}")
    a = mask_a > 0
    b = mask_b > 0
    intersection = int(np.count_nonzero(a & b))
    union = int(np.count_nonzero(a | b))
    return 1.0 if union == 0 else intersection / union


def translation_matrix(dx: float, dy: float) -> np.ndarray:
    return np.array([[1.0, 0.0, dx], [0.0, 1.0, dy]], dtype=np.float32)


def build_cases() -> tuple[list[Case], list[dict[str, object]]]:
    cases: list[Case] = []
    transforms: list[dict[str, object]] = []
    for source_id, kind in enumerate(("rich", "repeat", "weak"), start=1):
        source_name = f"source_{source_id:02d}_{kind}"
        image, roi, corners = make_scene(kind)
        height, width = roi.shape
        center = (width / 2.0, height / 2.0)
        operations: Iterable[tuple[str, np.ndarray, str]] = (
            ("identity", np.array([[1, 0, 0], [0, 1, 0]], dtype=np.float32), "几何不变"),
            ("translate", translation_matrix(12, -6), "右移12、上移6"),
            ("rotate", cv2.getRotationMatrix2D(center, 5.0, 1.0).astype(np.float32), "绕图像中心旋转5度"),
            ("scale", cv2.getRotationMatrix2D(center, 0.0, 0.9).astype(np.float32), "绕图像中心缩放0.9"),
            ("brightness", np.array([[1, 0, 0], [0, 1, 0]], dtype=np.float32), "亮度乘0.7，几何不变"),
            ("occlusion", np.array([[1, 0, 0], [0, 1, 0]], dtype=np.float32), "局部遮挡，几何不变"),
        )
        for index, (mode, matrix, note) in enumerate(operations, start=1):
            warped, warped_roi = transform_roi(image, roi, matrix, size=(width, height))
            if mode == "brightness":
                warped = np.clip(warped.astype(np.float32) * 0.7, 0, 255).astype(np.uint8)
            elif mode == "occlusion":
                warped[92:132, 180:230] = (25, 25, 25)
            case_id = f"d11_{source_id:02d}_{index:02d}_{mode}"
            target_corners = affine_points(corners, matrix)
            visible = bool(np.count_nonzero(warped_roi))
            cases.append(Case(case_id, source_name, mode, warped, warped_roi, matrix, target_corners, visible, note))
            transforms.append(
                {
                    "case_id": case_id,
                    "source_id": source_name,
                    "mode": mode,
                    "matrix_2x3": matrix.astype(float).tolist(),
                    "corners_xy": target_corners.astype(float).tolist(),
                    "valid": visible,
                    "note": note,
                }
            )
    return cases, transforms


def write_outputs(cases: list[Case], transforms: list[dict[str, object]], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    truth_dir = out_dir / "truth_rois"
    image_dir = out_dir / "images"
    truth_dir.mkdir(exist_ok=True)
    image_dir.mkdir(exist_ok=True)

    with (out_dir / "cases.csv").open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle)
        writer.writerow(["case_id", "source_id", "mode", "valid", "roi_pixels", "note"])
        for case in cases:
            cv2.imwrite(str(image_dir / f"{case.case_id}.png"), case.image)
            cv2.imwrite(str(truth_dir / f"{case.case_id}.png"), case.roi_mask)
            writer.writerow(
                [case.case_id, case.source_id, case.mode, int(case.valid), int(np.count_nonzero(case.roi_mask)), case.note]
            )
    (out_dir / "transforms.json").write_text(json.dumps(transforms, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # A compact visual summary helps compare the six transformations at a glance.
    tiles = []
    for case in cases[:6]:
        tile = case.image.copy()
        cv2.putText(tile, case.mode, (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 1, cv2.LINE_AA)
        tiles.append(cv2.resize(tile, (320, 240)))
    canvas = np.vstack([np.hstack(tiles[:3]), np.hstack(tiles[3:6])])
    cv2.imwrite(str(out_dir / "case_overview.png"), canvas)


def main() -> int:
    out_dir = output_root()
    cases, transforms = build_cases()
    write_outputs(cases, transforms, out_dir)

    # Two hand-checks from the lesson specification.
    point = np.array([[20.0, 30.0]], dtype=np.float32)
    moved = affine_points(point, translation_matrix(12, -6))[0]
    square_a = np.zeros((20, 30), dtype=np.uint8)
    square_b = np.zeros_like(square_a)
    square_a[5:15, 2:12] = 255
    square_b[5:15, 7:17] = 255
    hand_iou = mask_iou(square_a, square_b)
    identity_iou = mask_iou(cases[0].roi_mask, cases[0].roi_mask)
    print(f"D{DAY:02d} 几何扰动教学示例")
    print(f"输出目录：{out_dir}")
    print(f"案例数：{len(cases)}（3种纹理 × 6种单因素扰动），可见 ROI：{sum(c.valid for c in cases)}")
    print(f"平移检查：(20,30) + (12,-6) = ({moved[0]:.0f},{moved[1]:.0f})")
    print(f"IoU 检查：原样={identity_iou:.3f}；10×10 方块错开5像素={hand_iou:.3f}（预期1/3）")
    print("文件：cases.csv、transforms.json、case_overview.png、images/、truth_rois/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
