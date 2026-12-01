# 04 · C++ OpenCV 特征检测

- 教程：<https://www.runoob.com/opencv/cpp-opencv-feature-detection.html>
- 本地离线版：[教程原文.md](教程原文.md)（完整抓取，断网可读）
- 独立构建：[`CMakeLists.txt`](CMakeLists.txt) + [`build.ps1`](build.ps1)
- 难度：★★★☆☆
- 与本仓库的关系：`src/07` 已经做过 ORB + `BFMatcher` + `drawMatches`，这里补**角点、SIFT、单应矩阵**。

## 目标清单

### 角点检测

- [ ] `goodFeaturesToTrack`（Shi-Tomasi）检测角点，调整 `qualityLevel` 和 `minDistance` 观察变化
- [ ] `cornerHarris` 做 Harris 响应，阈值化后可视化
- [ ] 理解“强角点”和“边缘上的点”为什么被区分开

### 特征点与描述子

- [ ] `FastFeatureDetector`，设置 `threshold` 和 `nonmaxSuppression`
- [ ] `ORB::create(nfeatures)`，对比 500 / 1000 / 5000 个关键点
- [ ] `SIFT::create()`（本机可用，实测 `assets/butterfly.jpg` 约 1100 个关键点）
- [ ] `brisk` / `KAZE` / `AKAZE` 各跑一次，比较耗时与关键点数量
- [ ] （选读）`SURF`：本机构建**未开启** `OPENCV_ENABLE_NONFREE`，调用会抛
      `This algorithm is patented and is excluded in this configuration`，
      等价知识用 SIFT 代替即可
- [ ] 打印 `KeyPoint` 的 `pt`、`size`、`angle`、`response`、`octave`

### 匹配

- [ ] `BFMatcher(NORM_HAMMING, crossCheck=true)` 匹配 ORB
- [ ] `BFMatcher(NORM_L2)` 匹配 SIFT
- [ ] `FlannBasedMatcher` 加速匹配
- [ ] `knnMatch` + Lowe ratio test（0.75）过滤错误匹配
- [ ] `drawMatches` 画出好匹配

### 几何验证

- [ ] `findHomography(src, dst, RANSAC)` 求单应矩阵
- [ ] `perspectiveTransform` 把四个角点映射过去，画出目标位置
- [ ] 统计 RANSAC 的 inlier 数量

## 关键 API

| API | 用途 | 注意 |
|---|---|---|
| `goodFeaturesToTrack` | 角点 | 输入单通道灰度图 |
| `SIFT::create` | SIFT | `features2d.hpp` 即可 |
| `SURF::create` | SURF | 本机构建未启用 nonfree，会抛异常 |
| `BFMatcher` | 暴力匹配 | ORB 用 `NORM_HAMMING` |
| `knnMatch` | KNN 匹配 | 取前 2 个做 ratio test |
| `findHomography` | 单应 | `RANSAC` 抗误匹配 |
| `perspectiveTransform` | 点集投影 | 输入 `vector<Point2f>` |

## 动手任务

1. 用 `assets/butterfly.jpg` 和它自己旋转 30° 的版本做 SIFT 匹配，验证单应矩阵能把图转回去
2. 用 `assets/box.png` + `assets/box_in_scene.png` 做完整流程：SIFT → ratio test → RANSAC 单应 → 在场景图上画出目标框
3. 同一组图用 ORB 再做一遍，比较匹配数和耗时

## 常见坑

- ORB 描述子是**二进制**的，只能用 `NORM_HAMMING`，用 `NORM_L2` 匹配结果毫无意义
- SIFT 描述子是 `CV_32F`，用 `NORM_L2`
- `knnMatch` 返回的每次结果可能少于 k 个，访问 `matches[i][1]` 前要检查 `size() == 2`
- `findHomography` 至少需要 4 对点，点太少会返回空矩阵
- `drawMatches` 会创建一个很大的拼接图，关键点多时内存占用明显

## 代码放这里

本单元的示例文件已经预创建在 `code/` 目录中；文件目前只保留练习说明，你负责把教程代码写进去：

```text
study/04-feature-detection/code/01_harris.cpp
study/04-feature-detection/code/02_shi_tomasi.cpp
study/04-feature-detection/code/03_sift.cpp
study/04-feature-detection/code/04_surf.cpp
study/04-feature-detection/code/05_orb.cpp
study/04-feature-detection/code/06_bf_matcher.cpp
study/04-feature-detection/code/07_flann_matcher.cpp
study/04-feature-detection/code/08_radius_match.cpp
study/04-feature-detection/code/09_geometric_filter.cpp
```

### 在本目录编译

```powershell
.\build.ps1 -List
.\build.ps1 01_harris -Run
```

也可以手动使用本目录的 `CMakeLists.txt`：

```powershell
cmake -S . -B build -G "Visual Studio 16 2019" -A x64 -DOpenCV_DIR=E:/opencv/cmake/opencv4
cmake --build build --config Release --target 01_harris
```

> 运行时脚本会自动把工作目录切换到仓库根目录，所以教程中的 `study/.../assets/` 和 `output/` 路径可以直接使用。
