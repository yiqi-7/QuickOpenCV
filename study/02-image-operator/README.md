# 02 · C++ OpenCV 图像处理

- 教程：<https://www.runoob.com/opencv/cpp-opencv-image-operator.html>
- 难度：★★☆☆☆
- 与本仓库的关系：`src/04` 是入门版（灰度/高斯/中值/阈值/Canny/开运算），这里补齐**轮廓**和**直方图**。

## 目标清单

### 阈值处理

- [ ] `threshold` 的五种类型：`THRESH_BINARY` / `BINARY_INV` / `TRUNC` / `TOZERO` / `TOZERO_INV`
- [ ] `adaptiveThreshold` 自适应阈值，对比全局固定阈值在光照不均图片上的差别
- [ ] `THRESH_OTSU` 自动求阈值，并打印它算出来的值

### 平滑与形态学

- [ ] `blur` / `GaussianBlur` / `medianBlur` / `bilateralFilter` 四种平滑，对比边缘保留能力
- [ ] `erode` / `dilate`，以及 `getStructuringElement` 的矩形/椭圆/十字核
- [ ] `morphologyEx` 的 `OPEN` / `CLOSE` / `GRADIENT` / `TOPHAT` / `BLACKHAT`

### 边缘检测

- [ ] `Sobel` 分别求 x、y 方向梯度，再合成
- [ ] `Scharr` 相比 `Sobel` 的精度差异
- [ ] `Laplacian` 和 `Canny` 的结果对比，理解 Canny 为什么要先高斯

### 轮廓

- [ ] `findContours` + `drawContours`（注意 OpenCV 4 的返回值只有 2 个）
- [ ] `contourArea` 按面积过滤，只留下最大的几个
- [ ] `boundingRect` / `minAreaRect` / `minEnclosingCircle` / `approxPolyDP`
- [ ] `RETR_EXTERNAL` 与 `RETR_TREE` 的层级差别

### 直方图

- [ ] `calcHist` 统计灰度分布，用 `line` 画出来
- [ ] `equalizeHist` 直方图均衡
- [ ] `calcBackProject` 反向投影，做颜色定位

## 关键 API

| API | 用途 | 注意 |
|---|---|---|
| `threshold(src, dst, thresh, maxval, type)` | 阈值 | 输入建议单通道 |
| `adaptiveThreshold` | 自适应阈值 | 块大小必须是奇数 |
| `morphologyEx` | 组合形态学 | 核大小决定效果强度 |
| `findContours` | 找轮廓 | 输入是**二值图** |
| `approxPolyDP` | 多边形逼近 | 外接矩形倾斜时用它 |
| `calcHist` | 直方图 | 维度/范围参数容易写错 |
| `equalizeHist` | 均衡化 | 只能处理单通道 |

## 动手任务

1. 用 `assets/sudoku.png` 做一套“文档增强”：灰度 → 自适应阈值 → 开运算去噪 → 找最大轮廓
2. 用 `assets/sample.jpg` 画灰度直方图，保存为 `output/02_hist.png`
3. 对 `assets/butterfly.jpg` 做 bilateral 和 Gaussian 各一次，放大看翅膀边缘的差别

## 常见坑

- `findContours` 会**修改输入图**，需要保留原图就先 `clone()`
- OpenCV 4 的 `findContours` 返回 `(contours, hierarchy)` 两个值，不是三个
- `hierarchy` 是 `1×N×4`，取值用 `hierarchy.at<Vec4i>(0, i)`，不是 `at<int>`
- `adaptiveThreshold` 的 blockSize 是奇数且大于 1，传偶数会直接断言失败
- `medianBlur` 的 ksize 也必须是奇数（且大于 1）

## 代码放这里

```text
study/02-image-operator/code/contours.cpp
        ↓
.\build.ps1 02_image_operator_contours -Run
```
