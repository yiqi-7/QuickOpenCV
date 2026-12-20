#!/usr/bin/env python3
"""D16 完整教学示例：清单审计、ID 对齐与留出隔离。

脚本只依赖 Python 标准库。直接运行：
    python solution.py

默认把教学夹具的结果写入 ``runs/solutions/d16/``。也可以传入 JSON/CSV
清单和输出目录：
    python solution.py --manifest manifest.json --output runs/solutions/d16

清单的每行应包含 id、group_id、source、split、rgb、depth、mask、true_label。
审计不会悄悄删除坏行，而是把异常和行号写入 exceptions.csv。
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable, Mapping

DAY = 16
REQUIRED_FIELDS = (
    "id",
    "group_id",
    "source",
    "split",
    "rgb",
    "depth",
    "mask",
    "true_label",
)
KNOWN_LABELS = {"OK", "NG"}
HOLDOUT_SPLITS = {"holdout", "test", "independent_holdout"}
DEV_SPLITS = {"dev", "development", "validation", "val", "train"}


def _clean(value: Any) -> str:
    return "" if value is None else str(value).strip()


def _exception(code: str, message: str, row_number: int, row: Mapping[str, Any] | None = None) -> dict[str, Any]:
    row = row or {}
    return {
        "code": code,
        "message": message,
        "row_number": row_number,
        "id": _clean(row.get("id")),
        "group_id": _clean(row.get("group_id")),
        "split": _clean(row.get("split")),
    }


def audit_manifest(rows: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """审计字段、重复 ID、标签和输入路径，并返回可序列化的报告。

    ``rows`` 不会被修改。每一条诊断都带有清单中的 1-based 行号，方便
    复核原始文件。重复 ID 会给重复出现的每一行发出诊断。
    """

    normalized = [dict(row) for row in rows]
    exceptions: list[dict[str, Any]] = []
    by_id: dict[str, list[int]] = defaultdict(list)
    missing_by_field: Counter[str] = Counter()

    for row_number, row in enumerate(normalized, 1):
        sample_id = _clean(row.get("id"))
        if sample_id:
            by_id[sample_id].append(row_number)
        for field in REQUIRED_FIELDS:
            if not _clean(row.get(field)):
                code = f"MISSING_{field.upper()}"
                missing_by_field[field] += 1
                exceptions.append(_exception(code, f"缺少字段 {field}", row_number, row))
        label = _clean(row.get("true_label")).upper()
        if label and label not in KNOWN_LABELS:
            exceptions.append(_exception("UNKNOWN_LABEL", f"未知真值标签: {label}", row_number, row))

    for sample_id, row_numbers in sorted(by_id.items()):
        if len(row_numbers) > 1:
            for row_number in row_numbers:
                row = normalized[row_number - 1]
                exceptions.append(
                    _exception(
                        "DUPLICATE_ID",
                        f"ID {sample_id} 出现 {len(row_numbers)} 次，行号 {row_numbers}",
                        row_number,
                        row,
                    )
                )

    return {
        "required_fields": list(REQUIRED_FIELDS),
        "row_count": len(normalized),
        "unique_id_count": len(by_id),
        "missing_by_field": dict(missing_by_field),
        "duplicate_ids": {key: value for key, value in sorted(by_id.items()) if len(value) > 1},
        "exceptions": exceptions,
        "rows": normalized,
    }


def check_groups(rows: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """检查一个工件/轨段 group_id 是否跨越多个数据划分。"""

    normalized = [dict(row) for row in rows]
    groups: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(list))
    for row_number, row in enumerate(normalized, 1):
        group_id = _clean(row.get("group_id")) or "<EMPTY_GROUP>"
        split = _clean(row.get("split")).lower() or "<EMPTY_SPLIT>"
        groups[group_id][split].append(row_number)

    exceptions: list[dict[str, Any]] = []
    for group_id, split_rows in sorted(groups.items()):
        if len(split_rows) <= 1:
            continue
        split_names = sorted(split_rows)
        for split, row_numbers in sorted(split_rows.items()):
            for row_number in row_numbers:
                row = normalized[row_number - 1]
                exceptions.append(
                    _exception(
                        "GROUP_LEAKAGE",
                        f"group_id {group_id} 同时出现在 {split_names}",
                        row_number,
                        row,
                    )
                )
    return exceptions


def align_ids(rows: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """按稳定 ID 对齐两条路线，返回共同可评估 ID 与缺项统计。"""

    normalized = [dict(row) for row in rows]
    by_id: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for row in normalized:
        sample_id = _clean(row.get("id"))
        if sample_id:
            by_id[sample_id].append(row)

    common: list[str] = []
    missing_inputs: list[dict[str, Any]] = []
    for sample_id, records in sorted(by_id.items()):
        # 重复 ID 不自动挑一行；必须人工复核，避免把错误藏起来。
        if len(records) != 1:
            missing_inputs.append({"id": sample_id, "reason": "DUPLICATE_ID", "missing": []})
            continue
        row = records[0]
        missing = [field for field in ("rgb", "depth", "mask", "true_label") if not _clean(row.get(field))]
        if _clean(row.get("true_label")).upper() not in KNOWN_LABELS:
            missing.append("known_true_label")
        if missing:
            missing_inputs.append({"id": sample_id, "reason": "INCOMPLETE_INPUT", "missing": missing})
        else:
            common.append(sample_id)

    return {
        "common_evaluable_ids": common,
        "common_evaluable_count": len(common),
        "input_missing_count": len(missing_inputs),
        "input_missing": missing_inputs,
    }


def _load_manifest(path: Path) -> list[dict[str, Any]]:
    if path.suffix.lower() == ".csv":
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            return list(csv.DictReader(handle))
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if isinstance(payload, list):
        return [dict(item) for item in payload]
    if isinstance(payload, dict) and isinstance(payload.get("rows"), list):
        return [dict(item) for item in payload["rows"]]
    raise ValueError("manifest JSON 必须是数组，或包含 rows 数组的对象")


def _fixture_rows() -> list[dict[str, Any]]:
    """构造包含五类教学异常的独立小夹具。"""

    return [
        {"id": "S001", "group_id": "rail-A", "source": "camera-1", "split": "dev", "rgb": "S001.png", "depth": "S001.png", "mask": "S001.png", "true_label": "OK"},
        {"id": "S002", "group_id": "rail-A", "source": "camera-1", "split": "dev", "rgb": "S002.png", "depth": "S002.png", "mask": "S002.png", "true_label": "NG"},
        # 与 dev 共享 group，故意制造跨 split 泄漏。
        {"id": "S003", "group_id": "rail-A", "source": "camera-2", "split": "holdout", "rgb": "S003.png", "depth": "S003.png", "mask": "S003.png", "true_label": "NG"},
        # 缺深度记录。
        {"id": "S004", "group_id": "rail-B", "source": "camera-1", "split": "dev", "rgb": "S004.png", "depth": "", "mask": "S004.png", "true_label": "OK"},
        # 未知真值。
        {"id": "S005", "group_id": "rail-C", "source": "camera-1", "split": "dev", "rgb": "S005.png", "depth": "S005.png", "mask": "S005.png", "true_label": "UNKNOWN"},
        # 重复 ID。
        {"id": "S002", "group_id": "rail-D", "source": "camera-3", "split": "dev", "rgb": "S002-copy.png", "depth": "S002-copy.png", "mask": "S002-copy.png", "true_label": "NG"},
    ]


def _write_csv(path: Path, rows: list[Mapping[str, Any]], fieldnames: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field, "") for field in fieldnames})


def run(manifest_rows: Iterable[Mapping[str, Any]], output_dir: Path) -> dict[str, Any]:
    rows = [dict(row) for row in manifest_rows]
    output_dir.mkdir(parents=True, exist_ok=True)
    fieldnames = list(REQUIRED_FIELDS)

    audit = audit_manifest(rows)
    group_exceptions = check_groups(rows)
    alignment = align_ids(rows)
    exceptions = list(audit["exceptions"]) + group_exceptions

    labels = {_clean(row.get("true_label")).upper() for row in rows}
    if not (labels & KNOWN_LABELS):
        exceptions.append(_exception("NO_NORMAL_SAMPLE", "没有 OK/正常真值样本可供审计", 0))
    elif "OK" not in labels:
        exceptions.append(_exception("NO_NORMAL_SAMPLE", "没有 OK/正常真值样本可供审计", 0))

    holdout_rows = [row for row in rows if _clean(row.get("split")).lower() in HOLDOUT_SPLITS]
    if not holdout_rows:
        exceptions.append(_exception("NO_INDEPENDENT_HOLDOUT", "没有独立 holdout/test 划分", 0))

    dev_rows = [row for row in rows if row not in holdout_rows]
    status_codes = Counter(item["code"] for item in exceptions)
    report = {
        "day": f"D{DAY:02d}",
        "mode": "FIXTURE",
        "status": "REVIEW_REQUIRED" if exceptions else "PASS",
        "row_count": len(rows),
        "unique_id_count": audit["unique_id_count"],
        "exception_count": len(exceptions),
        "exception_counts": dict(sorted(status_codes.items())),
        "common_evaluable_ids": alignment["common_evaluable_ids"],
        "common_evaluable_count": alignment["common_evaluable_count"],
        "input_missing_count": alignment["input_missing_count"],
        "holdout_count": len(holdout_rows),
        "has_independent_holdout": bool(holdout_rows),
        "no_independent_holdout": not bool(holdout_rows),
        "missing_by_field": audit["missing_by_field"],
        "notes": [
            "按稳定 id 做 join；没有使用两个排序目录的 zip 配对。",
            "重复 ID、跨 group 划分、缺深度和未知标签必须人工复核。",
            "本夹具包含独立 holdout；真实清单没有 holdout 时会写 NO_INDEPENDENT_HOLDOUT。",
        ],
    }

    (output_dir / "audit.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    _write_csv(output_dir / "dev.csv", dev_rows, fieldnames)
    _write_csv(output_dir / "holdout.csv", holdout_rows, fieldnames)
    _write_csv(
        output_dir / "exceptions.csv",
        exceptions,
        ["code", "message", "row_number", "id", "group_id", "split"],
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="D16 清单审计与 ID 对齐教学程序")
    parser.add_argument("--manifest", type=Path, help="JSON/CSV 清单；省略时使用内置异常夹具")
    parser.add_argument("--output", type=Path, default=Path("runs/solutions/d16"), help="结果目录")
    args = parser.parse_args()

    rows = _load_manifest(args.manifest) if args.manifest else _fixture_rows()
    report = run(rows, args.output)
    print(f"D16 清单审计完成：共 {report['row_count']} 行，唯一 ID {report['unique_id_count']} 个。")
    print(f"异常 {report['exception_count']} 条；共同可评估 ID {report['common_evaluable_count']} 个。")
    print(f"独立留出：{'有' if report['has_independent_holdout'] else '无（NO_INDEPENDENT_HOLDOUT）'}。")
    print(f"结果已保存到：{args.output.resolve()}")


if __name__ == "__main__":
    main()
