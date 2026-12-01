# 05 · C++ OpenCV 高级图像处理

- 教程：<https://www.runoob.com/opencv/cpp-opencv-advanced-image-processing.html>
- 本地离线版：[教程原文.md](教程原文.md)（完整抓取，断网可读）
- 独立构建：[`CMakeLists.txt`](CMakeLists.txt) + [`build.ps1`](build.ps1)
- 难度：★★★☆☆
- 与本仓库的关系：全新内容。前面 04 课解决“让图看得清”，这里解决“从图里挖出更多信息”。

## 目标清单

### 图像金字塔

- [ ] `pyrDown` / `pyrUp`，理解每层分辨率减半
- [ ] 用金字塔做差分得到拉普拉斯金字塔，观察纹理在哪一层
- [ ] 用 `resize` + 高斯模糊手动实现一次 `pyrDown`，验证效果一致

### 频域处理

- [ ] `dft` 做傅里叶变换，用 `magnitude` + `log` 可视化频谱
- [ ] 在频域直接置零中心区域做理想低通，逆变换 `idft` 看模糊效果
- [ ] `copyMakeBorder` 的 `BORDER_OPTIMAL`/`BORDER_CONSTANT` 对频谱的影响

### 直方图进阶

- [ ] `equalizeHist` 与 `CLAHE`（`createCLAHE`）对比，理解局部均衡的优势
- [ ] `compareHist` 的四种方法（相关/卡方/交集/Bhattacharyya）比较两张图相似度

### 模板匹配

- [ ] `matchTemplate` 的六种方法，理解 `TM_CCOEFF_NORMED` 为什么最常用
- [ ] `minMaxLoc` 找最佳位置并画框
- [ ] 多尺度模板匹配（对模板做金字塔再匹配）

### 拼接与增强

- [ ] `Stitcher::create` + `stitch` 拼接两张有重叠的图
- [ ] `ximgproc::guidedFilter` 导向滤波，对比双边滤波
- [ ] `photo::fastNlMeansDenoisingColored` 去噪
- [ ] `photo::detailEnhance` 或 `seamlessClone` 做一次融合

## 关键 API

| API | 用途 | 注意 |
|---|---|---|
| `pyrDown` / `pyrUp` | 金字塔 | 尺寸减半/加倍 |
| `dft` / `idft` | 傅里叶 | 输入要 `CV_32F`，实部虚部分开 |
| `createCLAHE` | 局部均衡 | 只能单通道 |
| `matchTemplate` | 模板匹配 | 结果尺寸是 `(W-w+1, H-h+1)` |
| `Stitcher` | 拼接 | 可能返回 `STITCHER_ERR_*` |
| `guidedFilter` | 保边平滑 | 在 `ximgproc` 里 |

## 动手任务

1. 用 `assets/sudoku.png` 做 CLAHE，和 `equalizeHist` 的结果并排保存，观察局部对比度差异
2. 用 `assets/box.png` 作为模板在 `assets/box_in_scene.png` 上做 `TM_CCOEFF_NORMED` 匹配，输出匹配框和得分
3. 实现一个“低通滤波”程序：对 `assets/baboon.jpg` 的频谱只保留中心 10% 能量，再逆变换

## 常见坑

- `dft` 只接受 `CV_32F` / `CV_64F`，且实部和虚部要放在两个通道里
- 频谱可视化必须 `log(1 + magnitude)`，否则只看得到一个亮点
- `matchTemplate` 结果矩阵比原图小，画框时坐标是左上角，不是中心
- `Stitcher` 需要图像有足够重叠区，否则会失败
- `CLAHE` 对彩色图要先转 LAB 或 YCrCb，只对亮度通道做

## 代码放这里

本单元的示例文件已经预创建在 `code/` 目录中；文件目前只保留练习说明，你负责把教程代码写进去：

```text
study/05-advanced-image/code/01_watershed.cpp
study/05-advanced-image/code/02_contours.cpp
study/05-advanced-image/code/03_morphology.cpp
study/05-advanced-image/code/04_histogram.cpp
study/05-advanced-image/code/05_template_match.cpp
```

### 在本目录编译

```powershell
.\build.ps1 -List
.\build.ps1 01_watershed -Run
```

也可以手动使用本目录的 `CMakeLists.txt`：

```powershell
cmake -S . -B build -G "Visual Studio 16 2019" -A x64 -DOpenCV_DIR=E:/opencv/cmake/opencv4
cmake --build build --config Release --target 01_watershed
```

> 运行时脚本会自动把工作目录切换到仓库根目录，所以教程中的 `study/.../assets/` 和 `output/` 路径可以直接使用。
