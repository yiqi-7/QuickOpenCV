# 06 · C++ OpenCV 视频处理

- 教程：<https://www.runoob.com/opencv/cpp-opencv-video.html>
- 难度：★★★☆☆
- 与本仓库的关系：`src/05`（摄像头读帧 + 按键）、`src/06`（MOG2 背景减除）是入门版，这里补**录像、光流、跟踪**。

## 目标清单

### 输入输出

- [ ] `VideoCapture` 打开摄像头 / 视频文件，打印 `CAP_PROP_FRAME_WIDTH`、`FRAME_HEIGHT`、`FPS`
- [ ] `VideoWriter` 录制视频，理解 FourCC（`MJPG` / `XVID` / `mp4v`）和文件扩展名的对应关系
- [ ] 读视频文件时用 `CAP_PROP_POS_FRAMES` 跳帧，用 `CAP_PROP_FRAME_COUNT` 算总帧数
- [ ] 处理“摄像头打不开”和“读到空帧”两种情况，不让程序崩溃

### 运动检测

- [ ] 帧差法：`absdiff` + `threshold`，理解它为什么对缓慢运动不敏感
- [ ] `BackgroundSubtractorMOG2`，调 `history`、`varThreshold`、`detectShadows`
- [ ] `BackgroundSubtractorKNN` 和 `bgsegm::createBackgroundSubtractorGMG` 对比
- [ ] 对前景掩码做形态学开闭运算，去掉噪点

### 光流

- [ ] `calcOpticalFlowFarneback` 稠密光流，用 HSV 可视化方向和强度
- [ ] `goodFeaturesToTrack` + `calcOpticalFlowPyrLK` 稀疏光流，画出轨迹

### 目标跟踪

- [ ] `TrackerCSRT` / `TrackerKCF` / `TrackerMOSSE`（`tracking` 模块）
- [ ] 第一帧用 `selectROI` 或固定矩形初始化，之后逐帧 `update`
- [ ] `meanShift` / `CamShift` + 反向投影跟踪颜色目标

## 关键 API

| API | 用途 | 注意 |
|---|---|---|
| `VideoCapture cap(index)` | 打开摄像头 | `isOpened()` 必须检查 |
| `cap.read(frame)` | 读一帧 | 返回 false 表示结束 |
| `VideoWriter` | 写视频 | 尺寸和帧率要和源一致 |
| `absdiff` | 帧差 | 两帧同类型 |
| `createBackgroundSubtractorMOG2` | 背景减除 | `cv::Ptr<...MOG2>` 才能调 setter |
| `calcOpticalFlowFarneback` | 稠密光流 | 输出 `CV_32FC2` |
| `TrackerCSRT::create()` | 跟踪 | 要 `#include <opencv2/tracking.hpp>` |

## 动手任务

1. 写一个“录像 + 回放”程序：摄像头读 5 秒，写进 `output/06_record.avi`，再用 `VideoCapture` 读回来逐帧显示
2. 用 `assets/` 里任意视频（或自己录的）做 MOG2 + 形态学，框出最大运动目标
3. 用 CSRT 跟踪器跟踪画面里用手指定的一个区域，画出轨迹

## 常见坑

- `waitKey(1) & 0xFF`（按位与），写成 `&&` 会让所有按键都失效
- `VideoWriter` 打开失败最常见原因是 FourCC 或帧尺寸不匹配，`isOpened()` 要检查
- 静态构建的 OpenCV 可能不带某些编码器，`mp4v` 失败时改用 `MJPG` + `.avi`
- `Tracker` 的 API 在 OpenCV 4.5+ 换成了 `tracking::TrackerCSRT`，旧教程里的 `TrackerCSRT::create()` 需要加命名空间
- MOG2 的掩码里 **127 是阴影**，0 是背景，255 是前景，统计时要分开处理

## 代码放这里

```text
study/06-video/code/optical_flow.cpp
        ↓
.\build.ps1 06_video_optical_flow -Run
```
