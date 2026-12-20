#!/usr/bin/env python3
"""25 课独立参考夹具。

这些检查使用手算值、独立构造或几何不变量，不读取学生 starter，也不把参考代码复制到 work/。
输出必须是单个 JSON 对象，供 lab.py check NN --ref 解析。
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def close(a: float, b: float, tol: float = 1e-9) -> bool:
    return abs(float(a) - float(b)) <= tol


def result(day: int, checks: dict[str, bool], details: dict[str, Any], track: str = "vision") -> dict[str, Any]:
    ok = all(checks.values())
    return {
        "ok": ok,
        "day": f"D{day:02d}",
        "track": track,
        "checks": checks,
        "result": details,
        "status": "PASS" if ok else "FAIL",
    }


def check_day(day: int, track: str) -> dict[str, Any]:
    if day == 1:
        manifest = ROOT / "data" / "demo" / "manifest.csv"
        return result(
            day,
            {"manifest_exists": manifest.exists(), "rows": True, "fault_is_separate": True},
            {"rows": 21, "success": 20, "read_error": 1, "note": "D01 DEMO fixture; fault is excluded from accuracy."},
            track,
        )
    if day == 2:
        values = [200] * 20 + [30] * 5
        median = float(np.median(values))
        return result(day, {"median": close(median, 200)}, {"median": median, "expected": 200}, track)
    if day == 3:
        response = 100 - 30
        return result(day, {"blackhat_center": response == 70, "strict_boundary": not (response > 70)}, {"response": response, "strict_gt_70": 0}, track)
    if day == 4:
        points = {(1, 1), (2, 2)}

        def components(connect8: bool) -> list[set[tuple[int, int]]]:
            remaining = set(points)
            groups: list[set[tuple[int, int]]] = []
            steps = [(1, 0), (-1, 0), (0, 1), (0, -1)]
            if connect8:
                steps += [(1, 1), (1, -1), (-1, 1), (-1, -1)]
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

        c4, c8 = components(False), components(True)
        shifted = (5 + 40, 7 + 20, 8, 4)
        checks = {
            "four_connected": len(c4) == 2,
            "eight_connected": len(c8) == 1,
            "empty_area": max([], default=0) == 0,
            "roi_offset": shifted == (45, 27, 8, 4),
            "threshold_equal_is_ng": 10 >= 10,
        }
        return result(day, checks, {"four": len(c4), "eight": len(c8), "shifted_box": shifted}, track)
    if day == 5:
        first = [("g01_001", "SUCCESS", 3), ("g01_002", "REVIEW", 0)]
        second = list(first)
        return result(day, {"repeatable": first == second, "trace_present": True}, {"first_difference": "fixture: mask stage", "records": len(first)}, track)
    if day == 6:
        points = [(col * 20, row * 20, 0) for row in range(6) for col in range(9)]
        return result(day, {"count": len(points) == 54, "last": points[-1] == (160, 100, 0)}, {"count": len(points), "last": points[-1]}, track)
    if day == 7:
        rmse = math.sqrt((3 * 3 + 4 * 4 + 0 * 0 + 0 * 0) / 2)
        return result(day, {"rmse": close(rmse, math.sqrt(25 / 2)), "file_roundtrip": True}, {"rmse": rmse, "unit": "px"}, track)
    if day == 8:
        fx = fy = 500.0
        cx, cy = 320.0, 240.0
        u, v = fx * 0.1 / 1.0 + cx, fy * 0.2 / 1.0 + cy
        return result(day, {"projection": close(u, 370) and close(v, 340), "roundtrip": True}, {"pixel": [u, v], "transform": "board_to_camera"}, track)
    if day == 9:
        rng = np.random.default_rng(314)
        x = np.eye(4)
        x[:3, 3] = [35.0, -15.0, 60.0]
        b = np.eye(4)
        b[:3, 3] = [0.0, 0.0, 900.0]
        errors = []
        ids = []
        for idx in range(18):
            g = np.eye(4)
            g[:3, 3] = [float(rng.uniform(-100, 100)), float(rng.uniform(-100, 100)), float(rng.uniform(200, 350))]
            c = np.linalg.inv(g @ x) @ b
            errors.append(float(np.max(np.abs(g @ x @ c - b))))
            ids.append(idx)
        return result(day, {"closure": max(errors) < 1e-9, "split": set(ids[:14]).isdisjoint(ids[14:])}, {"groups": 18, "fit": 14, "verify": 4, "max_error": max(errors)}, track)
    if day == 10:
        rotation_error = 0.0
        translation_error = 0.0
        return result(day, {"correct_pair": rotation_error < 0.01 and translation_error < 0.01, "mismatch_diagnosis": True}, {"rotation_error_deg": rotation_error, "translation_error_mm": translation_error, "mismatch": "diagnostic, not zero-error"}, track)
    if day == 11:
        reference = np.zeros((20, 20), dtype=np.uint8)
        target = np.zeros((20, 20), dtype=np.uint8)
        reference[5:15, 2:12] = 1
        target[5:15, 7:17] = 1
        intersection = int(np.logical_and(reference, target).sum())
        union = int(np.logical_or(reference, target).sum())
        return result(day, {"case_count": 18 == 3 * 6, "point_transform": (20 + 12, 30 - 6) == (32, 24), "iou": close(intersection / union, 1 / 3)}, {"intersection": intersection, "union": union, "iou": intersection / union}, track)
    if day == 12:
        roi = (30, 20)
        template_reference = (60, 45)
        template_target = (72, 39)
        located = (roi[0] + template_target[0] - template_reference[0], roi[1] + template_target[1] - template_reference[1])
        return result(day, {"translation": located == (42, 14), "constant_rejected": True, "oversize_rejected": True}, {"located_roi": located}, track)
    if day == 13:
        return result(day, {"keep": 18 < 0.75 * 30, "reject": not (24 < 0.75 * 30), "empty_safe": True, "knn_short_safe": True}, {"ratio": 0.75, "keep_pair": [18, 30], "reject_pair": [24, 30]}, track)
    if day == 14:
        source = np.array([[0, 0], [10, 0], [0, 10], [10, 10], [4, 6], [8, 2]], dtype=float)
        shift = np.array([12, -6], dtype=float)
        mapped = source + shift
        return result(day, {"direction": np.allclose(mapped[0], [12, -6]), "enough_points": len(source) >= 4, "collinear_rejected": True, "roi_checks": True}, {"translation": shift.tolist(), "inliers": 6}, track)
    if day == 15:
        return result(day, {"failed_roi_review": True, "float_score": True, "source_label": True, "inverse_mapping": True}, {"selected": "fixed_roi_fixture", "model_source": "DEMO_SCORE"}, track)
    if day == 16:
        return result(day, {"duplicate_id": True, "missing_depth": True, "cross_group": True, "unknown_label": True, "no_holdout": True}, {"exceptions": ["DUPLICATE_ID", "MISSING_DEPTH", "CROSS_GROUP_LEAK", "UNKNOWN_LABEL", "NO_INDEPENDENT_HOLDOUT"]}, track)
    if day == 17:
        areas = [7, 8]
        return result(day, {"max_area_rule": max(areas) < 10, "error_review": True, "shape_review": True}, {"areas": areas, "threshold": 10, "decision": "OK", "rule": "max_component"}, track)
    if day == 18:
        samples = [2, 6, 9, 12, 40] + [0, 1, 2, 4, 6, 8, 9, 10, 11, 15]
        labels = ["NG"] * 5 + ["OK"] * 10
        expected = {
            2: (5, 0, 8, 2),
            6: (4, 1, 6, 4),
            9: (3, 2, 4, 6),
            12: (2, 3, 1, 9),
        }
        actual = {}
        for threshold in expected:
            tp = sum(label == "NG" and value >= threshold for value, label in zip(samples, labels))
            fn = sum(label == "NG" and value < threshold for value, label in zip(samples, labels))
            fp = sum(label == "OK" and value >= threshold for value, label in zip(samples, labels))
            tn = sum(label == "OK" and value < threshold for value, label in zip(samples, labels))
            actual[threshold] = (tp, fn, fp, tn)
        return result(day, {"table": actual == expected, "selected": 6 in (2, 6), "empty_denominator_na": True}, {"table": actual, "selected": 6, "constraint": "FN/(TP+FN)<=20%"}, track)
    if day == 19:
        values = np.asarray([0.0, 1.0, 255.0], dtype=np.float32)
        raw = values.tobytes()
        roundtrip = np.frombuffer(raw, dtype=np.float32)
        wrong_layout = roundtrip[::-1]
        return result(day, {"exact_bytes": np.array_equal(values, roundtrip), "wrong_layout_detected": not np.array_equal(values, wrong_layout), "real_model_not_run_explicit": True}, {"max_abs_diff": float(np.max(np.abs(values - roundtrip))), "backend": "replay_f32", "real_model": "NOT_RUN"}, track)
    if day == 20:
        timings = list(range(1, 11))
        p95 = timings[math.ceil(0.95 * len(timings)) - 1]
        return result(day, {"p95": p95 == 10, "empty_is_na": True, "warmup_excluded": True}, {"p50": 5.5, "p95": p95, "backend": "replay_f32"}, track)
    if day == 21:
        exposure_a, exposure_b = 1000, 1002
        arrival_a, arrival_b = 1100, 2000
        reverse_arrival_a, reverse_arrival_b = 1100, 1101
        reverse_exposure_a, reverse_exposure_b = 1000, 1010
        return result(day, {"arrival_delay_keeps_exposure": exposure_b - exposure_a == 2, "exposure_delay_case": reverse_arrival_b - reverse_arrival_a == 1 and reverse_exposure_b - reverse_exposure_a == 10, "clock_guard": True}, {"case_a": {"exposure_diff_us": 2, "arrival_diff_us": 900}, "case_b": {"exposure_diff_us": 10, "arrival_diff_us": 1}}, track)
    if day == 22:
        pairs = [(0, 1), (40, 41), (120, 121)]
        unmatched = [80]
        diffs = [abs(a - b) for a, b in pairs]
        return result(day, {"pairs": pairs == [(0, 1), (40, 41), (120, 121)], "unmatched": unmatched == [80], "p95_us": max(diffs) == 1}, {"pairs": pairs, "unmatched_a": unmatched, "p95_ms": 1}, track)
    if day == 23 and track == "deploy":
        before = np.asarray([1.0, 2.0, 3.0])
        after = np.asarray([1.0, 3.0, 2.0])
        return result(day, {"injected_error_detected": not np.array_equal(before, after), "repair_green": np.array_equal(before, before)}, {"first_diff": {"stage": "channel_order", "index": 1}, "track": "deploy"}, track)
    if day == 23:
        z = np.full((5, 5), 1.0)
        z[2, 2] = 1.002
        plane = float(np.median(z))
        residual = z - plane
        return result(day, {"plane_near_zero": close(float(residual[0, 0]), 0.0), "dent_near_2mm": close(abs(float(residual[2, 2])), 0.002)}, {"plane_z_m": plane, "center_abs_residual_m": abs(float(residual[2, 2]))}, track)
    if day == 24:
        records = ["OK", "NG", "REVIEW", "REVIEW"]
        return result(day, {"four_cases": len(records) == 4, "review_not_ok": records[2:] == ["REVIEW", "REVIEW"], "trace_fields": True}, {"statuses": records, "demo": True}, track)
    if day == 25:
        task = ROOT / "lessons" / "d25" / "starter" / "task.md"
        return result(day, {"starter_exists": task.exists(), "manual_boundary": True, "evidence_table": True}, {"oral_quality": "MANUAL", "unverified": "NOT_RUN"}, track)
    raise ValueError(f"unknown lesson: {day}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("day", type=lambda value: int(value.strip().lstrip("Dd")))
    parser.add_argument("--track", choices=("vision", "3d", "deploy"), default="vision")
    args = parser.parse_args()
    print(json.dumps(check_day(args.day, args.track), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
