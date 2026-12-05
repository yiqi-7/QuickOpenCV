# 08 · C++ OpenCV 项目实战

- 教程：<https://www.runoob.com/opencv/cpp-opencv-project-practice.html>
- 本地离线版：[教程原文.md](教程原文.md)（完整抓取，断网可读）
- 独立构建：[`CMakeLists.txt`](CMakeLists.txt) + [`build.ps1`](build.ps1)
- 难度：★★★★☆
- 目的：把前面 7 个模块串成能演示的完整功能，每个都可以单独作为一个小作品。

## 配套素材与模型

本单元 `study/08-projects/assets/` 已备好全部文件，不需要额外下载：

| 文件 | 大小 | 用途 |
|---|---|---|
| `image.jpg` / `input.jpg` | 89 KB | 通用输入图（柠檬/橙子照片） |
| `car.jpg` | 391 KB | 真实车辆照片（大众甲壳虫），用于车牌检测 |
| `background.jpg` | 75 KB | 背景图 / 运动检测场景 |
| `overlay.png` | 2.6 KB | 带透明通道，用于 AR 叠加 |
| `video.mp4` | 239 KB | 合成视频，用于逐帧处理 |
| `haarcascade_frontalface_default.xml` | 908 KB | 人脸检测级联模型 |
| `haarcascade_russian_plate_number.xml` | 74 KB | 车牌检测级联模型 |
| `coco.names` | 0.6 KB | YOLO 的 80 个 COCO 类别名 |
| `yolov3-tiny.cfg` | 1.9 KB | YOLO 网络结构配置 |
| `yolov3-tiny.weights` | 33.8 MB | YOLO 权重 |

> YOLO 用的是 **yolov3-tiny**，不是完整 yolov3。完整版权重 236 MB，超过 GitHub 单文件 100 MB 限制，无法随仓库分发；tiny 版 33.8 MB，输出格式与完整版一致（80 类、`N×85`），解析代码通用，只是精度略低。要换完整版时只需改文件名。

## 项目清单

### 项目 1：人脸检测（最经典，素材齐全）

- [ ] `CascadeClassifier` 加载 Haar 模型
- [ ] `detectMultiScale` 检测，调 `scaleFactor` / `minNeighbors` / `minSize`
- [ ] 画出人脸框，统计人数

本单元已内置级联模型，直接用 `study/08-projects/assets/` 下的文件即可。OpenCV 安装目录里还有更多：

```text
E:\opencv\Release\etc\haarcascades\haarcascade_frontalface_default.xml
E:\opencv\Release\etc\haarcascades\haarcascade_eye.xml
```

用 `study/08-projects/assets/image.jpg` 或摄像头实时检测都可以。

### 项目 2：文档扫描仪（透视矫正）

- [ ] 灰度 → 高斯 → Canny → 找轮廓 → `approxPolyDP` 找四边形
- [ ] `getPerspectiveTransform` + `warpPerspective` 把文档拉正
- [ ] 转灰度 + 自适应阈值，得到“扫描件”效果

素材：`assets/sudoku.png`（在仓库根目录的 `assets/`）

### 项目 3：物体识别（模板匹配 + 特征匹配两种做法）

- [ ] 模板匹配版：`matchTemplate` + `minMaxLoc`
- [ ] 特征匹配版：SIFT + ratio test + `findHomography` + RANSAC
- [ ] 在同一张场景图上对比两种方法：模板匹配对旋转/缩放鲁棒性差，特征匹配更好

素材：`assets/box.png` + `assets/box_in_scene.png`（在仓库根目录的 `assets/`）

### 项目 4：全景拼接

- [ ] `Stitcher::create` 拼接多张有重叠的图
- [ ] 用同一张图水平平移生成“伪全景”数据来测试
- [ ] 保存拼接结果，观察接缝和黑边

### 项目 5：实时马赛克/隐私打码

- [ ] 摄像头读帧 → 检测人脸 → 对人脸区域 `resize` 缩小再放大
- [ ] 或者用均值/高斯模糊替换面部
- [ ] `waitKey` 加按键切换“马赛克 / 模糊 / 关闭”

### 项目 6（选做）：二维码识别

- [ ] `QRCodeDetector::detectAndDecode`
- [ ] 理解它需要相对清晰的正面二维码；本机没有 `wechat_qrcode` 的模型文件，只能用内置实现

## 关键 API

| API | 用途 | 注意 |
|---|---|---|
| `CascadeClassifier` | Haar 检测 | `load` 失败时 `empty()` 为 true |
| `detectMultiScale` | 多尺度检测 | 返回 `vector<Rect>` |
| `approxPolyDP` | 找四边形 | 先用弧长算 epsilon |
| `getPerspectiveTransform` | 四点透视 | 输入输出各 4 个 `Point2f` |
| `QRCodeDetector` | 二维码 | `detectAndDecode` 一步到位 |
| `Stitcher::stitch` | 拼接 | 检查返回状态码 |

## 常见坑

- Haar 检测输入必须是灰度图，传彩色图会断言失败
- `detectMultiScale` 的 `minNeighbors` 太小会大量误检，3～5 比较稳妥
- 透视变换的四个点顺序必须一致（左上、右上、右下、左下），顺序错了图会被翻转
- 摄像头 + 检测的循环里，检测很慢时不要每帧都检测，可以隔帧检测、中间帧复用结果
- 静态构建下 `wechat_qrcode` 需要额外模型文件，没配置时不要直接调用

## 代码放这里

本单元的示例文件已经预创建在 `code/` 目录中；文件目前只保留练习说明，你负责把教程代码写进去：

```text
study/08-projects/code/01_grayscale_filter.cpp
study/08-projects/code/02_gaussian_blur.cpp
study/08-projects/code/04_face_detection.cpp
study/08-projects/code/05_plate_detection.cpp
study/08-projects/code/06_ar_overlay.cpp
study/08-projects/code/07_motion_detection.cpp
study/08-projects/code/08_object_tracking.cpp
study/08-projects/code/09_yolo_detection.cpp
study/08-projects/code/10_realtime_video_effect.cpp
```

### 在本目录编译

```powershell
.\build.ps1 -List
.\build.ps1 01_grayscale_filter -Run
```

也可以手动使用本目录的 `CMakeLists.txt`：

```powershell
cmake -S . -B build -G "Visual Studio 16 2019" -A x64 -DOpenCV_DIR=E:/opencv/cmake/opencv4
cmake --build build --config Release --target 01_grayscale_filter
```

> 运行时脚本会自动把工作目录切换到仓库根目录，所以教程中的 `study/.../assets/` 和 `output/` 路径可以直接使用。
