"""D23 默认三维路线学生骨架。

先完成 backproject 与 plane_residual，再用本课独立 fixture 验证。
部署路线在同目录的 deploy.cpp 中单独学习，不会自动替代本文件。
"""

from __future__ import annotations

import numpy as np


def backproject(depth: np.ndarray, fx: float, fy: float, cx: float, cy: float, scale: float):
    """TODO: 将相机 Z 深度反投影为 N×3 点。"""
    raise NotImplementedError("TODO(D23): backproject")


def plane_residual(points: np.ndarray, plane: np.ndarray) -> np.ndarray:
    """TODO: 返回点到平面的有符号距离。plane=[a,b,c,d]。"""
    raise NotImplementedError("TODO(D23): plane_residual")


if __name__ == "__main__":
    print("D23 starter: choose the 3d route or open deploy.cpp for deployment track")
