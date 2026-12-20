#!/usr/bin/env python3
"""D18 完整教学示例：阈值扫描、四格表和锁定策略。

只使用 Python 标准库，直接运行即可生成：
``runs/solutions/d18/sweep.csv``、``tradeoff.png``、``locked_policy.json``。

判定约定是 NG 为正类，面积 ``>= T`` 自动判 NG。REVIEW 单列，既不算
TP/TN，也不算 FN/FP；覆盖率和复核数另行报告。
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import struct
import zlib
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

DAY = 18
DEFAULT_NG = [2, 6, 9, 12, 40]
DEFAULT_OK = [0, 1, 2, 4, 6, 8, 9, 10, 11, 15]
DEFAULT_THRESHOLDS = [2, 6, 9, 12]


def _as_record(item: Any, label: str | None = None) -> dict[str, Any]:
    if isinstance(item, Mapping):
        area = item.get("area", item.get("max_area"))
        true_label = item.get("true_label", item.get("label", label))
        status = str(item.get("status", "AUTO")).upper()
        sample_id = item.get("id", "")
    elif isinstance(item, (tuple, list)) and len(item) >= 2:
        sample_id, area = item[0], item[1]
        true_label = label
        status = "AUTO"
    else:
        sample_id, area, true_label, status = "", item, label, "AUTO"
    if area is None:
        raise ValueError(f"样本 {sample_id} 缺少面积")
    return {
        "id": str(sample_id),
        "area": float(area),
        "true_label": str(true_label or "").upper(),
        "status": status,
    }


def _records_from_groups(ng_areas: Iterable[Any], ok_areas: Iterable[Any]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for index, item in enumerate(ng_areas, 1):
        records.append(_as_record(item, "NG") if isinstance(item, Mapping) else _as_record(item, "NG"))
        records[-1]["id"] = records[-1]["id"] or f"NG{index:03d}"
    for index, item in enumerate(ok_areas, 1):
        records.append(_as_record(item, "OK") if isinstance(item, Mapping) else _as_record(item, "OK"))
        records[-1]["id"] = records[-1]["id"] or f"OK{index:03d}"
    return records


def count_confusion(samples: Iterable[Mapping[str, Any]], threshold: float) -> dict[str, Any]:
    """对一组带真值样本计算四格表和覆盖率。

    规则：NG 是正类，面积 >= threshold 判 NG。缺失面积、未知标签或显式
    ``status=REVIEW`` 的样本进入复核，不参与四格表。
    """

    tp = tn = fp = fn = 0
    review = 0
    review_by_label = {"NG": 0, "OK": 0, "UNKNOWN": 0}
    total = 0
    for raw in samples:
        total += 1
        item = dict(raw)
        label = str(item.get("true_label", item.get("label", ""))).upper()
        status = str(item.get("status", "AUTO")).upper()
        area = item.get("area", item.get("max_area"))
        try:
            auto = status == "AUTO" and label in {"NG", "OK"} and area is not None and math.isfinite(float(area))
        except (TypeError, ValueError):
            auto = False
        if not auto:
            review += 1
            review_by_label[label if label in review_by_label else "UNKNOWN"] += 1
            continue
        predicted_ng = float(area) >= threshold
        if label == "NG" and predicted_ng:
            tp += 1
        elif label == "NG":
            fn += 1
        elif predicted_ng:
            fp += 1
        else:
            tn += 1

    ng_total = tp + fn
    ok_total = tn + fp
    fn_rate = (fn / ng_total) if ng_total else None
    fp_rate = (fp / ok_total) if ok_total else None
    auto_count = tp + tn + fp + fn
    return {
        "threshold": threshold,
        "TP": tp,
        "FN": fn,
        "FP": fp,
        "TN": tn,
        "review": review,
        "review_by_label": review_by_label,
        "total": total,
        "auto_count": auto_count,
        "coverage": auto_count / total if total else None,
        "fn_rate": fn_rate,
        "fp_rate": fp_rate,
        "ng_total": ng_total,
        "ok_total": ok_total,
    }


def sweep_area(
    ng_areas: Iterable[Any],
    ok_areas: Iterable[Any],
    thresholds: Iterable[float] = DEFAULT_THRESHOLDS,
    *,
    review: Iterable[Mapping[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """扫描候选面积阈值，保留原始计数与分母。"""

    records = _records_from_groups(ng_areas, ok_areas)
    if review:
        records.extend(dict(item) for item in review)
    result = []
    for threshold in thresholds:
        row = count_confusion(records, float(threshold))
        row["threshold"] = float(threshold)
        result.append(row)
    return result


def pick_threshold(rows: Sequence[Mapping[str, Any]], max_fn_rate: float = 0.20) -> dict[str, Any]:
    """在漏检约束下选过杀率最低者，平局按 FN 和阈值排序。"""

    if not rows:
        return {"status": "NO_FEASIBLE_THRESHOLD", "reason": "没有候选阈值"}
    if any(int(row.get("ng_total", int(row.get("TP", 0)) + int(row.get("FN", 0)))) == 0 for row in rows):
        return {"status": "NO_FEASIBLE_THRESHOLD", "reason": "缺少 NG 真值，不能计算漏检约束"}
    if any(int(row.get("ok_total", int(row.get("TN", 0)) + int(row.get("FP", 0)))) == 0 for row in rows):
        return {"status": "NO_FEASIBLE_THRESHOLD", "reason": "缺少 OK 真值，不能自动推荐双指标最优阈值"}

    feasible = []
    for row in rows:
        fn_rate = row.get("fn_rate")
        if fn_rate is not None and float(fn_rate) <= max_fn_rate:
            feasible.append(row)
    if not feasible:
        return {
            "status": "NO_FEASIBLE_THRESHOLD",
            "reason": f"没有阈值满足 FN rate <= {max_fn_rate:.1%}",
            "max_fn_rate": max_fn_rate,
        }
    selected = min(
        feasible,
        key=lambda row: (
            float("inf") if row.get("fp_rate") is None else float(row["fp_rate"]),
            float("inf") if row.get("fn_rate") is None else float(row["fn_rate"]),
            float(row["threshold"]),
        ),
    )
    return {
        "status": "LOCKED",
        "threshold": selected["threshold"],
        "max_fn_rate": max_fn_rate,
        "selected": dict(selected),
        "reason": "在漏检约束可行档中选择过杀率最低；平局按漏检率和较小阈值处理",
    }


def _png(path: Path, width: int, height: int, pixels: list[tuple[int, int, int]]) -> None:
    """保存 RGB PNG，避免教学脚本依赖 matplotlib。"""

    if len(pixels) != width * height:
        raise ValueError("像素尺寸不匹配")
    raw = bytearray()
    for row in range(height):
        raw.append(0)
        for col in range(width):
            raw.extend(max(0, min(255, int(v))) for v in pixels[row * width + col])

    def chunk(name: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), level=6))
    png += chunk(b"IEND", b"")
    path.write_bytes(png)


def _plot_tradeoff(path: Path, rows: Sequence[Mapping[str, Any]]) -> None:
    width, height = 640, 360
    pixels = [(248, 249, 251)] * (width * height)
    left, top, right, bottom = 64, 24, 24, 48
    plot_w, plot_h = width - left - right, height - top - bottom

    def set_pixel(x: int, y: int, color: tuple[int, int, int]) -> None:
        if 0 <= x < width and 0 <= y < height:
            pixels[y * width + x] = color

    def line(x0: int, y0: int, x1: int, y1: int, color: tuple[int, int, int]) -> None:
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        for step in range(steps + 1):
            x = round(x0 + (x1 - x0) * step / steps)
            y = round(y0 + (y1 - y0) * step / steps)
            set_pixel(x, y, color)
            for dx, dy in ((1, 0), (0, 1)):
                set_pixel(x + dx, y + dy, color)

    for x in range(left, left + plot_w + 1):
        set_pixel(x, top + plot_h, (60, 60, 60))
    for y in range(top, top + plot_h + 1):
        set_pixel(left, y, (60, 60, 60))
    max_rate = max([float(row["fn_rate"]) for row in rows if row.get("fn_rate") is not None] +
                   [float(row["fp_rate"]) for row in rows if row.get("fp_rate") is not None] + [1.0])
    max_rate = max(1.0, max_rate)
    points: dict[str, list[tuple[int, int]]] = {"fn_rate": [], "fp_rate": []}
    for index, row in enumerate(rows):
        x = left + round((index / max(1, len(rows) - 1)) * plot_w)
        for key in points:
            value = row.get(key)
            if value is not None:
                y = top + plot_h - round(float(value) / max_rate * plot_h)
                points[key].append((x, y))
    for key, color in (("fn_rate", (210, 54, 54)), ("fp_rate", (45, 93, 180))):
        for a, b in zip(points[key], points[key][1:]):
            line(*a, *b, color)
        for x, y in points[key]:
            for dx in range(-3, 4):
                for dy in range(-3, 4):
                    set_pixel(x + dx, y + dy, color)
    _png(path, width, height, pixels)


def _fmt_rate(value: float | None) -> str:
    return "N/A" if value is None else f"{value:.1%}"


def run(output_dir: Path) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    rows = sweep_area(DEFAULT_NG, DEFAULT_OK, DEFAULT_THRESHOLDS)
    selected = pick_threshold(rows, max_fn_rate=0.20)
    sweep_fields = ["threshold", "TP", "FN", "FP", "TN", "review", "total", "auto_count", "coverage", "fn_rate", "fp_rate", "ng_total", "ok_total"]
    with (output_dir / "sweep.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=sweep_fields)
        writer.writeheader()
        for row in rows:
            output = dict(row)
            output["coverage"] = "N/A" if output["coverage"] is None else f"{output['coverage']:.6f}"
            output["fn_rate"] = _fmt_rate(output["fn_rate"])
            output["fp_rate"] = _fmt_rate(output["fp_rate"])
            writer.writerow({field: output.get(field, "") for field in sweep_fields})
    _plot_tradeoff(output_dir / "tradeoff.png", rows)

    policy = {
        "day": "D18",
        "mode": "FIXTURE",
        "status": selected["status"],
        "selected_threshold": selected.get("threshold"),
        "selection": selected,
        "evaluation_grid": "8x8 toy score map; area is pixel count",
        "postprocess": "binary score >= T, 4-connected components, max component area",
        "localizer": "toy connected-component finder",
        "model": "teaching area replay (no production model)",
        "missing_value_policy": "REVIEW; excluded from four-cell table, report coverage separately",
        "manifest_version": "d18-fixture-v1",
        "candidate_thresholds": DEFAULT_THRESHOLDS,
        "samples": {"NG": DEFAULT_NG, "OK": DEFAULT_OK},
        "notes": [
            "NG 是正类；FN=FN/(TP+FN)，FP=FP/(TN+FP)，分母为零写 N/A。",
            "15 张玩具样本在 FN 上限 20% 时锁定 T=6。",
            "低样本夹具只用于教学，不能声称满足产线要求。",
        ],
    }
    (output_dir / "locked_policy.json").write_text(json.dumps(policy, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"rows": rows, "selected": selected, "policy": policy}


def main() -> None:
    parser = argparse.ArgumentParser(description="D18 阈值扫描与四格表教学程序")
    parser.add_argument("--output", type=Path, default=Path("runs/solutions/d18"), help="结果目录")
    args = parser.parse_args()
    result = run(args.output)
    selected = result["selected"]
    print("D18 阈值扫描完成：NG 为正类，REVIEW 单列，不计入四格表。")
    for row in result["rows"]:
        print(f"T={row['threshold']:.0f}: TP={row['TP']} FN={row['FN']} FP={row['FP']} TN={row['TN']}，"
              f"漏检率={_fmt_rate(row['fn_rate'])}，过杀率={_fmt_rate(row['fp_rate'])}")
    print(f"漏检上限 20% 的锁定结果：{selected.get('threshold', selected['status'])}。")
    print(f"结果已保存到：{args.output.resolve()}")


if __name__ == "__main__":
    main()
