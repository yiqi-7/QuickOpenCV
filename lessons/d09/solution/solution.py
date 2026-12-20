"""D09 教学源码：带真值的眼在手上（eye-in-hand）仿真。

坐标约定：T_A_B 把 B 系坐标变到 A 系。已知
    G_i X C_i = B,    C_i = inverse(G_i X) B
其中 G=base<-gripper，X=gripper<-camera，C=camera<-target，
B=base<-target。运行后保存 14 组拟合、4 组验证以及独立真值文件。
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Iterable

import numpy as np


def _Rx(deg: float) -> np.ndarray:
    a = np.deg2rad(deg); c, s = np.cos(a), np.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], float)


def _Ry(deg: float) -> np.ndarray:
    a = np.deg2rad(deg); c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], float)


def _Rz(deg: float) -> np.ndarray:
    a = np.deg2rad(deg); c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)


def make_transform(rotation: np.ndarray | None = None, translation: Iterable[float] | None = None) -> np.ndarray:
    """构造齐次 SE(3) 变换，末行固定为 [0,0,0,1]。"""
    T = np.eye(4, dtype=float)
    T[:3, :3] = np.eye(3) if rotation is None else np.asarray(rotation, float).reshape(3, 3)
    T[:3, 3] = np.zeros(3) if translation is None else np.asarray(list(translation), float)
    return T


def inverse_se3(T: np.ndarray) -> np.ndarray:
    """刚体变换求逆：R^-1=R^T，t^-1=-R^T t。"""
    T = np.asarray(T, float).reshape(4, 4)
    R, t = T[:3, :3], T[:3, 3]
    inv = np.eye(4)
    inv[:3, :3] = R.T
    inv[:3, 3] = -R.T @ t
    return inv


def rotation_error_deg(R: np.ndarray) -> float:
    value = np.clip((np.trace(R) - 1.0) / 2.0, -1.0, 1.0)
    return float(np.rad2deg(np.arccos(value)))


def random_gripper_poses(seed: int = 314, count: int = 18) -> list[np.ndarray]:
    rng = np.random.default_rng(seed)
    poses = []
    for _ in range(count):
        # 三个方向分别覆盖 -25..25 度，平移单位统一为 mm。
        R = _Rz(rng.uniform(-25, 25)) @ _Ry(rng.uniform(-25, 25)) @ _Rx(rng.uniform(-25, 25))
        t = [rng.uniform(-100, 100), rng.uniform(-100, 100), rng.uniform(200, 350)]
        poses.append(make_transform(R, t))
    return poses


def simulate_pairs(seed: int = 314, count: int = 18, noise_rot_deg: float = 0.0, noise_trans_mm: float = 0.0) -> dict:
    """生成 G、C 对，并返回闭合误差；噪声只加到观测 C，不改真值。"""
    X = make_transform(_Rz(12) @ _Ry(-8) @ _Rx(5), [35, -15, 60])
    B = make_transform(np.eye(3), [0, 0, 900])
    rng = np.random.default_rng(seed + 1)
    pairs = []
    for i, G in enumerate(random_gripper_poses(seed, count), 1):
        C = inverse_se3(G @ X) @ B
        if noise_rot_deg or noise_trans_mm:
            nr = _Rz(rng.normal(0, noise_rot_deg)) @ _Ry(rng.normal(0, noise_rot_deg)) @ _Rx(rng.normal(0, noise_rot_deg))
            nt = rng.normal(0, noise_trans_mm, 3)
            C = C @ make_transform(nr, nt)
        closure = G @ X @ C
        pairs.append({"id": i, "G": G, "C": C, "closure": closure})
    return {"X": X, "B": B, "pairs": pairs}


def _flat(T: np.ndarray) -> list[float]:
    return [float(x) for x in np.asarray(T).reshape(-1)]


def _write_pairs(path: Path, pairs: list[dict]) -> None:
    fields = ["id"] + [f"G{i}{j}" for i in range(4) for j in range(4)] + [f"C{i}{j}" for i in range(4) for j in range(4)] + ["closure_rot_deg", "closure_trans_mm"]
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(fields)
        for p in pairs:
            err_R = p["closure"][:3, :3]
            err_t = p["closure"][:3, 3] - np.array([0, 0, 900.0])
            w.writerow([p["id"], *_flat(p["G"]), *_flat(p["C"]), rotation_error_deg(err_R), float(np.linalg.norm(err_t))])


def main() -> None:
    parser = argparse.ArgumentParser(description="D09 眼在手上真值仿真")
    parser.add_argument("--out", type=Path, default=Path("runs/solutions/d09"))
    parser.add_argument("--noise-rot-deg", type=float, default=0.0, help="可选：C 的旋转噪声标准差")
    parser.add_argument("--noise-trans-mm", type=float, default=0.0, help="可选：C 的平移噪声标准差")
    args = parser.parse_args(); out: Path = args.out; out.mkdir(parents=True, exist_ok=True)
    sim = simulate_pairs(noise_rot_deg=args.noise_rot_deg, noise_trans_mm=args.noise_trans_mm)
    pairs = sim["pairs"]
    fit, verify = pairs[:14], pairs[14:]
    _write_pairs(out / "pairs_fit.csv", fit); _write_pairs(out / "pairs_verify.csv", verify)
    closure = []
    for p in pairs:
        delta = inverse_se3(sim["B"]) @ p["closure"]
        closure.append({"id": p["id"], "rotation_deg": rotation_error_deg(delta[:3, :3]), "translation_mm": float(np.linalg.norm(delta[:3, 3]))})
    truth = {
        "lesson": "D09", "mode": "TEACHING/SYNTHETIC_GROUND_TRUTH", "seed": 314, "count": 18,
        "fit_ids": [p["id"] for p in fit], "verify_ids": [p["id"] for p in verify],
        "X_gripper_camera": _flat(sim["X"]), "B_base_target": _flat(sim["B"]),
        "noise": {"rotation_std_deg": args.noise_rot_deg, "translation_std_mm": args.noise_trans_mm},
        "closure_errors": closure,
    }
    (out / "truth.json").write_text(json.dumps(truth, ensure_ascii=False, indent=2), encoding="utf-8")
    max_r = max(x["rotation_deg"] for x in closure); max_t = max(x["translation_mm"] for x in closure)
    summary = {"lesson": "D09", "fit_count": len(fit), "verify_count": len(verify), "id_disjoint": not ({p["id"] for p in fit} & {p["id"] for p in verify}), "max_closure_rotation_deg": max_r, "max_closure_translation_mm": max_t, "status": "PASS" if max_r < 1e-8 and max_t < 1e-8 else "CHECK_NOISE"}
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "README.md").write_text("# D09 眼在手上真值仿真\n\n`pairs_fit.csv` 是前 14 组，`pairs_verify.csv` 是后 4 组；`truth.json` 单独保存 X/B 真值。每组都检查 `G @ X @ C = B`，并将旋转、平移单位统一为 mm。可用 `--noise-rot-deg`、`--noise-trans-mm` 观察噪声如何破坏闭合。\n", encoding="utf-8")
    print("D09 眼在手上真值仿真完成")
    print(f"18 组：拟合 {len(fit)} 组，验证 {len(verify)} 组，ID 不交叉={truth['fit_ids'][-1] < truth['verify_ids'][0]}")
    print(f"闭合最大误差：旋转 {max_r:.3e} deg，平移 {max_t:.3e} mm；输出：{out}")


if __name__ == "__main__":
    main()
