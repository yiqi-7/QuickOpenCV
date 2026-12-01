# 03 · C++ OpenCV 基本模块

- 教程：<https://www.runoob.com/opencv/cpp-opencv-basic-modules.html>
- 本地离线版：[教程原文.md](教程原文.md)（完整抓取，断网可读）
- 独立构建：[`CMakeLists.txt`](CMakeLists.txt) + [`build.ps1`](build.ps1)
- 难度：★★☆☆☆
- 目的：把“哪个函数在哪个头文件 / 哪个模块”这件事弄清楚，避免到处 `#include <opencv2/opencv.hpp>`。

## 模块与头文件对照

| 模块 | 头文件 | 典型内容 |
|---|---|---|
| `core` | `opencv2/core.hpp` | `Mat`、`Point`、`Size`、`Rect`、`Scalar`、`Vec`、`RNG`、`norm`、`FileStorage` |
| `imgproc` | `opencv2/imgproc.hpp` | 滤波、形态学、边缘、轮廓、几何变换、绘图 |
| `imgcodecs` | `opencv2/imgcodecs.hpp` | `imread`、`imwrite`、`imdecode`、`imencode` |
| `highgui` | `opencv2/highgui.hpp` | `imshow`、`waitKey`、`namedWindow`、`setMouseCallback`、`createTrackbar` |
| `videoio` | `opencv2/videoio.hpp` | `VideoCapture`、`VideoWriter` |
| `video` | `opencv2/video.hpp` | 背景减除、光流、跟踪 |
| `calib3d` | `opencv2/calib3d.hpp` | 标定、`solvePnP`、单应、立体视觉 |
| `features2d` | `opencv2/features2d.hpp` | ORB、FAST、匹配器 |
| `dnn` | `opencv2/dnn.hpp` | ONNX 推理 |
| `ml` | `opencv2/ml.hpp` | KNN、SVM、决策树 |
| `objdetect` | `opencv2/objdetect.hpp` | Haar / HOG / 二维码 |

## 目标清单

- [ ] 只用最小头文件编译一个程序（例如只用 `core` + `imgcodecs`），确认不是必须 `opencv.hpp`
- [ ] 用 `FileStorage` 把一组参数（`Mat`、`int`、`string`）写进 `.yml` 再读回来
- [ ] 用 `RNG` 生成随机数，并用 `randu` / `randn` 填充 `Mat`
- [ ] 用 `norm` 的三种范数（`NORM_L1` / `NORM_L2` / `NORM_INF`）比较两个 `Mat`
- [ ] 用 `getTickCount` 粗测一个循环的耗时（更规范的写法见 09 模块）
- [ ] 用 `createTrackbar` 做一个可拖动参数的窗口，实时调整 Canny 阈值
- [ ] 用 `setMouseCallback` 打印鼠标点击的坐标
- [ ] 用绘图函数画线、矩形、圆、椭圆、多边形、文字，并理解 `Scalar` 的 BGR 顺序

## 关键 API

| API | 用途 | 注意 |
|---|---|---|
| `FileStorage` | 读写 yml/json | `isOpened()` 要检查 |
| `RNG rng(seed)` | 随机数 | `rng.uniform(a, b)` |
| `randu` / `randn` | 填充随机矩阵 | 需先创建正确类型 |
| `norm(a, b, NORM_L2)` | 距离/范数 | 两个 Mat 尺寸类型要一致 |
| `createTrackbar` | 滑动条 | 回调里拿到的是 int |
| `setMouseCallback` | 鼠标事件 | 回调签名固定 |
| `polylines` | 画多边形 | 点集要包成 `vector<vector<Point>>` |

## 动手任务

1. 写一个“参数面板”程序：三个 trackbar 控制 Canny 的低阈值、高阈值、高斯核大小，实时显示结果
2. 用 `FileStorage` 保存上一题的参数，下次启动自动读回
3. 验证 `Scalar(0, 0, 255)` 是红色而不是蓝色（BGR 顺序）

## 常见坑

- `Scalar` 是 **BGR**：`Scalar(255, 0, 0)` 是蓝色
- `createTrackbar` 的回调是全局函数或 lambda，捕获变量要注意生命周期
- `namedWindow` 在 `WINDOW_AUTOSIZE` 下不能 `resizeWindow`
- `FileStorage` 写完要让它析构（或作用域结束），文件才会真正落盘
- 头文件能少 include 就少 include，编译会快很多

## 代码放这里

本单元的示例文件已经预创建在 `code/` 目录中；文件目前只保留练习说明，你负责把教程代码写进去：

```text
study/03-basic-modules/code/01_core_mat.cpp
study/03-basic-modules/code/02_imgproc.cpp
study/03-basic-modules/code/03_highgui.cpp
study/03-basic-modules/code/04_videoio.cpp
study/03-basic-modules/code/05_calib3d.cpp
study/03-basic-modules/code/06_dnn.cpp
```

### 在本目录编译

```powershell
.\build.ps1 -List
.\build.ps1 01_core_mat -Run
```

也可以手动使用本目录的 `CMakeLists.txt`：

```powershell
cmake -S . -B build -G "Visual Studio 16 2019" -A x64 -DOpenCV_DIR=E:/opencv/cmake/opencv4
cmake --build build --config Release --target 01_core_mat
```

> 运行时脚本会自动把工作目录切换到仓库根目录，所以教程中的 `study/.../assets/` 和 `output/` 路径可以直接使用。
