#!/usr/bin/env python3
"""D20 完整教学示例：锁定配置后复测指标和端到端延迟。

程序使用可复现的教学计时序列，避免把本机偶然负载误当成产线性能。它
仍然实现真实报告中必须明确的边界：预热不计入正式样本，模型加载单列，
总延迟单独排序计算 P50/P95，不能把各阶段 P95 相加。

直接运行：
    python solution.py

默认生成 ``runs/solutions/d20/timings.csv``、``metrics.csv`` 和 ``report.md``。
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import platform
import statistics
import sys
import time
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

DAY = 20


def validate_lock(policy: Mapping[str, Any]) -> dict[str, Any]:
    """校验 D18 锁定配置是否包含可追溯字段。"""

    required = {
        "selected_threshold": "阈值",
        "evaluation_grid": "评估网格",
        "postprocess": "后处理",
        "localizer": "定位器",
        "model": "模型标识",
        "missing_value_policy": "缺失值策略",
        "manifest_version": "清单版本",
    }
    missing = [field for field in required if policy.get(field) in (None, "")]
    result = {
        "valid": not missing,
        "missing": missing,
        "checked_fields": list(required),
        "message": "锁定配置完整" if not missing else "缺少锁定字段：" + ", ".join(missing),
    }
    return result


def percentile_nearest_rank(values: Sequence[float], percentile: float) -> float | None:
    """按最近秩定义百分位：升序第 ceil(p*n) 项（p 为 0..1）。"""

    if not values:
        return None
    if not 0.0 <= percentile <= 1.0:
        raise ValueError("percentile 必须在 [0, 1] 内")
    ordered = sorted(float(value) for value in values)
    rank = max(1, math.ceil(percentile * len(ordered)))
    return ordered[rank - 1]


def summarize_latency(
    total_ms: Iterable[float],
    *,
    warmup_count: int = 10,
    formal_count: int | None = None,
    stage_ms: Mapping[str, Sequence[float]] | None = None,
    backend: str = "TEACHING_REPLAY",
    timing_boundary: str = "从读图开始到给出 OK/NG 判定；含预处理、定位、推理、后处理；不含写盘",
) -> dict[str, Any]:
    """汇总总延迟和各阶段延迟。总 P95 独立计算，不累加阶段 P95。"""

    values = [float(value) for value in total_ms]
    if formal_count is not None and len(values) != formal_count:
        raise ValueError(f"正式计时数量应为 {formal_count}，实际 {len(values)}")
    result: dict[str, Any] = {
        "backend": backend,
        "batch": 1,
        "warmup_count": warmup_count,
        "formal_count": len(values),
        "timing_boundary": timing_boundary,
        "includes_write": False,
        # P50 报中位数（偶数样本取中间两项平均）；P95 按课程要求用最近秩。
        "p50_ms": statistics.median(values) if values else None,
        "p95_ms": percentile_nearest_rank(values, 0.95),
        "mean_ms": statistics.fmean(values) if values else None,
        "throughput_per_second": (len(values) / (sum(values) / 1000.0)) if values and sum(values) > 0 else None,
        "cold_start_ms": None,
        "stage_percentiles": {},
    }
    if stage_ms:
        for name, sequence in stage_ms.items():
            stage_values = [float(value) for value in sequence]
            result["stage_percentiles"][name] = {
                "p50_ms": percentile_nearest_rank(stage_values, 0.50),
                "p95_ms": percentile_nearest_rank(stage_values, 0.95),
                "mean_ms": statistics.fmean(stage_values) if stage_values else None,
            }
    return result


def make_report(
    output_path: Path,
    lock: Mapping[str, Any],
    lock_check: Mapping[str, Any],
    latency: Mapping[str, Any],
    metrics: Mapping[str, Any],
) -> None:
    """写出可追溯的中文 Markdown 报告。"""

    independent = "有独立留出组" if metrics.get("has_independent_holdout") else "同一验证集的探索性复算（无独立留出组）"
    p50 = "N/A" if latency.get("p50_ms") is None else f"{latency['p50_ms']:.3f} ms"
    p95 = "N/A" if latency.get("p95_ms") is None else f"{latency['p95_ms']:.3f} ms"
    throughput = "N/A" if latency.get("throughput_per_second") is None else f"{latency['throughput_per_second']:.3f} 样本/秒"
    lines = [
        "# D20 锁定配置复测报告",
        "",
        f"> {independent}",
        "",
        "## 锁定配置",
        "",
        f"- 配置校验：**{'通过' if lock_check.get('valid') else '失败'}**（{lock_check.get('message')}）",
        f"- 阈值：`{lock.get('selected_threshold')}`",
        f"- 评估网格：`{lock.get('evaluation_grid')}`",
        f"- 后处理：`{lock.get('postprocess')}`",
        f"- 定位器：`{lock.get('localizer')}`",
        f"- 模型/路线：`{lock.get('model')}`",
        f"- 缺失值策略：`{lock.get('missing_value_policy')}`",
        f"- 清单版本：`{lock.get('manifest_version')}`",
        "",
        "## 预测指标",
        "",
        "| 路线 | 总数 | 自动判定 | FN | FP | REVIEW | 覆盖率 |",
        "|---|---:|---:|---:|---:|---:|---:|",
        f"| 教学面积回放 | {metrics.get('total', 0)} | {metrics.get('auto_count', 0)} | {metrics.get('FN', 0)} | {metrics.get('FP', 0)} | {metrics.get('review', 0)} | {metrics.get('coverage_text', 'N/A')} |",
        "",
        "REVIEW 不被当作正确或错误；FN/FP 只在自动判定且真值已知的样本上计算。",
        "",
        "## 性能计时",
        "",
        f"- 后端：`{latency.get('backend')}`；设备：`{platform.platform()}`；Python：`{platform.python_version()}`",
        f"- batch：`{latency.get('batch')}`；预热：`{latency.get('warmup_count')}` 次；正式：`{latency.get('formal_count')}` 次",
        f"- 计时边界：{latency.get('timing_boundary')}",
        f"- 是否含写盘：`{'是' if latency.get('includes_write') else '否'}`；模型加载单列，未并入总延迟",
        f"- 总延迟 P50：**{p50}**；总延迟 P95（最近秩）：**{p95}**",
        f"- 串行吞吐：**{throughput}**（正式样本数 / 实际总秒数）",
        "- 阶段 P95 仅用于诊断，未相加作为端到端 P95；回放路线推理耗时记为 N/A/教学回放。",
        "",
        "## 限制",
        "",
        "- 这是标准库教学回放，不能替代真实 DCPNet、设备同步、排队和写盘的现场节拍测试。",
        "- 低样本数结果只用于检查计数、分位数和报告边界，不能声称达成产线指标。",
    ]
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _default_lock() -> dict[str, Any]:
    return {
        "day": "D18",
        "selected_threshold": 6,
        "evaluation_grid": "8x8 toy score map; area is pixel count",
        "postprocess": "binary score >= T, 4-connected components, max component area",
        "localizer": "toy connected-component finder",
        "model": "teaching area replay (no production model)",
        "missing_value_policy": "REVIEW; excluded from four-cell table, report coverage separately",
        "manifest_version": "d18-fixture-v1",
    }


def _fixture_metrics(threshold: float) -> dict[str, Any]:
    # 同 D18 的锁定阈值，对同一开发夹具复测；第三张图模拟定位失败进入 REVIEW。
    samples = [
        ("NG-001", "NG", 2.0, "AUTO"),
        ("NG-002", "NG", 6.0, "AUTO"),
        ("NG-003", "NG", 9.0, "AUTO"),
        ("NG-004", "NG", 12.0, "AUTO"),
        ("NG-005", "NG", 40.0, "AUTO"),
        ("OK-001", "OK", 0.0, "AUTO"),
        ("OK-002", "OK", 1.0, "AUTO"),
        ("OK-003", "OK", 2.0, "AUTO"),
        ("OK-004", "OK", 4.0, "AUTO"),
        ("OK-005", "OK", 6.0, "AUTO"),
        ("OK-006", "OK", 8.0, "AUTO"),
        ("OK-007", "OK", 9.0, "AUTO"),
        ("OK-008", "OK", 10.0, "AUTO"),
        ("OK-009", "OK", 11.0, "AUTO"),
        ("OK-010", "OK", 15.0, "AUTO"),
        ("REVIEW-001", "NG", None, "REVIEW"),
    ]
    tp = fn = fp = tn = review = 0
    for _, label, area, status in samples:
        if status != "AUTO" or area is None:
            review += 1
            continue
        predicted_ng = area >= threshold
        if label == "NG" and predicted_ng:
            tp += 1
        elif label == "NG":
            fn += 1
        elif predicted_ng:
            fp += 1
        else:
            tn += 1
    auto_count = tp + tn + fp + fn
    total = len(samples)
    return {
        "route": "TEACHING_AREA_REPLAY",
        "total": total,
        "auto_count": auto_count,
        "TP": tp,
        "FN": fn,
        "FP": fp,
        "TN": tn,
        "review": review,
        "coverage": auto_count / total if total else None,
        "coverage_text": f"{auto_count / total:.1%}" if total else "N/A",
        "has_independent_holdout": False,
        "notes": "REVIEW 不计入四格表；没有独立留出组",
    }


def run(output_dir: Path, lock: Mapping[str, Any] | None = None) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    lock_data = dict(lock or _default_lock())
    lock_check = validate_lock(lock_data)
    metrics = _fixture_metrics(float(lock_data.get("selected_threshold", 6)))

    # 预热序列不写入正式 timings.csv。正式序列为 1..10 ms 循环十次，
    # 使最近秩 P95 明确为 10 ms，中位数为 (5+6)/2=5.5 ms。
    warmup = [1.0 + (index % 3) * 0.1 for index in range(10)]
    formal = [float((index % 10) + 1) for index in range(100)]
    stage = {
        "read_image": [value * 0.20 for value in formal],
        "preprocess": [value * 0.15 for value in formal],
        "localize": [value * 0.10 for value in formal],
        "inference": [],  # 分数图回放路线不执行真实推理。
        "postprocess": [value * 0.55 for value in formal],
    }
    latency = summarize_latency(
        formal,
        warmup_count=len(warmup),
        formal_count=100,
        stage_ms=stage,
        backend="TEACHING_REPLAY",
        timing_boundary="从读图开始到给出 OK/NG 判定；含读图、预处理、定位、后处理；不含写盘；回放推理为 N/A",
    )
    latency["warmup_values_ms"] = warmup

    with (output_dir / "timings.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["iteration", "total_ms", "includes_write", "synchronized", "backend"])
        for index, value in enumerate(formal, 1):
            writer.writerow([index, f"{value:.3f}", "false", "true", latency["backend"]])

    metric_fields = ["route", "total", "auto_count", "TP", "FN", "FP", "TN", "review", "coverage", "has_independent_holdout", "notes"]
    with (output_dir / "metrics.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=metric_fields)
        writer.writeheader()
        writer.writerow({field: metrics.get(field, "") for field in metric_fields})

    make_report(output_dir / "report.md", lock_data, lock_check, latency, metrics)
    (output_dir / "lock.json").write_text(json.dumps({"lock": lock_data, "validation": lock_check}, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"lock": lock_data, "lock_check": lock_check, "metrics": metrics, "latency": latency}


def main() -> None:
    parser = argparse.ArgumentParser(description="D20 锁定配置和 P50/P95 教学程序")
    parser.add_argument("--lock", type=Path, help="可选 D18 locked_policy.json")
    parser.add_argument("--output", type=Path, default=Path("runs/solutions/d20"), help="结果目录")
    args = parser.parse_args()
    lock = None
    if args.lock:
        lock = json.loads(args.lock.read_text(encoding="utf-8"))
        # 允许直接传完整 locked_policy，也允许传嵌套 lock 对象。
        if isinstance(lock, Mapping) and isinstance(lock.get("lock"), Mapping):
            lock = lock["lock"]
    result = run(args.output, lock)
    latency = result["latency"]
    metrics = result["metrics"]
    print("D20 锁定配置复测完成：锁定阈值、后处理、定位器、模型和清单版本已校验。")
    print(f"预测指标：总数 {metrics['total']}，FN={metrics['FN']}，FP={metrics['FP']}，REVIEW={metrics['review']}，覆盖率={metrics['coverage_text']}。")
    print(f"正式计时 {latency['formal_count']} 次（预热 {latency['warmup_count']} 次不计入）：P50={latency['p50_ms']:.3f} ms，P95={latency['p95_ms']:.3f} ms，吞吐={latency['throughput_per_second']:.3f}/秒。")
    print("回放路线推理时间：N/A；真实模型未运行。")
    print(f"结果已保存到：{args.output.resolve()}")


if __name__ == "__main__":
    main()
