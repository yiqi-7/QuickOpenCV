#!/usr/bin/env python3
"""D23 部署路线 B：逐阶段定位跨后端推理差异。

运行：python deploy.py [--output runs/solutions/d23/deploy]
比较固定的 CPU/FP32/batch=1 教学张量，只注入一个变量（BGR/RGB 通道顺序），
输出 diagnosis.md 和 regression.csv。数字是 DEMO/FIXTURE/TEACHING，真实模型 NOT_RUN。
"""
from __future__ import annotations
import argparse
import csv
from pathlib import Path


def compare_stages(reference: dict[str, list[float]], candidate: dict[str, list[float]], tolerance: float = 1e-6) -> dict[str, object]:
    """按阶段、索引和数值比较，返回第一个超过容差的差异。"""
    for stage in reference:
        if stage not in candidate:
            return {"stage": stage, "index": "missing", "reference": "present", "candidate": "missing", "abs_diff": None}
        ref_values, got_values = reference[stage], candidate[stage]
        if len(ref_values) != len(got_values):
            return {"stage": stage, "index": "shape", "reference": len(ref_values), "candidate": len(got_values), "abs_diff": None}
        for index, (ref, got) in enumerate(zip(ref_values, got_values)):
            diff = abs(ref - got)
            if diff > tolerance:
                return {"stage": stage, "index": index, "reference": ref, "candidate": got, "abs_diff": diff}
    return {"stage": "PASS", "index": None, "reference": None, "candidate": None, "abs_diff": 0.0}


def run(output: Path) -> dict[str, object]:
    output.mkdir(parents=True, exist_ok=True)
    # 锁定 CPU、FP32、batch1；候选只在 decode 阶段交换 RGB/BGR。
    reference = {"decode": [0.10, 0.20, 0.30], "resize": [0.10, 0.20, 0.30], "normalize": [-0.80, -0.60, -0.40], "output": [0.15, 0.85]}
    candidate = {"decode": [0.30, 0.20, 0.10], "resize": [0.30, 0.20, 0.10], "normalize": [-0.40, -0.60, -0.80], "output": [0.80, 0.20]}
    first = compare_stages(reference, candidate)
    fixed = compare_stages(reference, reference)
    with (output / "regression.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["case", "stage", "index", "reference", "candidate", "abs_diff"])
        writer.writeheader()
        writer.writerow({"case": "wrong_rgb_order", **first})
        writer.writerow({"case": "fixed_rgb_order", **fixed})
    diagnosis = f"""# D23 部署诊断（DEMO/FIXTURE/TEACHING）

## 环境锁定

- backend：CPU
- dtype：FP32
- batch：1
- 输入：固定三通道教学张量

## 首个差异

`{first['stage']}` 阶段、索引 `{first['index']}` 首次超过 `1e-6`，参考值 `{first['reference']}`，候选值 `{first['candidate']}`，绝对差 `{first['abs_diff']}`。
本例只注入 RGB/BGR 顺序错误；修复后回归结果为 `{fixed['stage']}`。

## 结论与边界

逐阶段保存数组能把问题缩小到具体张量，再一次只修一个变量。真实权重、真实后端和不支持算子回放均为 `NOT_RUN`；请用同一输入补充真实回归。
"""
    (output / "diagnosis.md").write_text(diagnosis, encoding="utf-8")
    return {"first_difference": first, "fixed": fixed}


def main() -> int:
    parser = argparse.ArgumentParser(description="D23 部署阶段差异诊断")
    parser.add_argument("--output", type=Path, help="输出目录")
    args = parser.parse_args()
    output = args.output or (Path(__file__).resolve().parents[3] / "runs" / "solutions" / "d23" / "deploy")
    result = run(output)
    first = result["first_difference"]
    print(f"D23 deploy 完成：首个差异在 {first['stage']}[{first['index']}]，已生成 diagnosis.md、regression.csv")
    print("中文摘要：锁定 CPU/FP32/batch1，每次只修一个变量；RGB/BGR 错误可被 decode 阶段定位。")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
