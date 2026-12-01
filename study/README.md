# 进阶学习区（study/）

这里是按 [菜鸟教程 C++ OpenCV](https://www.runoob.com/opencv/cpp-opencv-basic.html) 的 9 个模块组织的学习区。

和 `src/` 的区别：

| 目录 | 定位 |
|---|---|
| `src/` | 入门 11 课，配有完整讲义和验收标准 |
| `study/` | 进阶专题，按教程模块划分，每个目录一份学习清单 + 你自己的代码 |

## 模块列表

| 序号 | 目录 | 主题 | 教程链接 | 难度 | 与 `src/` 的衔接 |
|---|---|---|---|---|---|
| 01 | [`01-basics/`](01-basics/README.md) | 基础操作 | [链接](https://www.runoob.com/opencv/cpp-opencv-basic.html) | ★☆☆☆☆ | `src/00`～`src/03` 已覆盖大部分 |
| 02 | [`02-image-operator/`](02-image-operator/README.md) | 图像处理 | [链接](https://www.runoob.com/opencv/cpp-opencv-image-operator.html) | ★★☆☆☆ | `src/04` 是入门版，这里补轮廓/直方图 |
| 03 | [`03-basic-modules/`](03-basic-modules/README.md) | 基本模块 | [链接](https://www.runoob.com/opencv/cpp-opencv-basic-modules.html) | ★★☆☆☆ | 打通 core/imgproc/highgui 的模块边界 |
| 04 | [`04-feature-detection/`](04-feature-detection/README.md) | 特征检测 | [链接](https://www.runoob.com/opencv/cpp-opencv-feature-detection.html) | ★★★☆☆ | `src/07` 是 ORB 入门，这里补 SIFT/单应 |
| 05 | [`05-advanced-image/`](05-advanced-image/README.md) | 高级图像处理 | [链接](https://www.runoob.com/opencv/cpp-opencv-advanced-image-processing.html) | ★★★☆☆ | 全新内容（金字塔/傅里叶/CLAHE） |
| 06 | [`06-video/`](06-video/README.md) | 视频处理 | [链接](https://www.runoob.com/opencv/cpp-opencv-video.html) | ★★★☆☆ | `src/05`、`src/06` 是入门版 |
| 07 | [`07-ml-dl/`](07-ml-dl/README.md) | 机器学习 | [链接](https://www.runoob.com/opencv/cpp-opencv-ml-deep-learning.html) | ★★★★☆ | `src/09` 是 DNN 入门 |
| 08 | [`08-projects/`](08-projects/README.md) | 项目实战 | [链接](https://www.runoob.com/opencv/cpp-opencv-project-practice.html) | ★★★★☆ | 综合运用 |
| 09 | [`09-performance/`](09-performance/README.md) | 性能优化 | [链接](https://www.runoob.com/opencv/cpp-opencv-performance-optimization.html) | ★★★★☆ | 让前面写的东西真正快起来 |

## 教程原文（离线备份）

每个模块目录下都有一份 `教程原文.md`，是菜鸟教程对应页面的完整抓取（正文 + 全部代码块），
断网也能看。文件开头标注了原文地址和抓取时间，内容以原站为准。

## 代码放哪、怎么编译

每个模块下都有 `code/` 目录。教程原文中的每个完整示例都已经预创建了同名 `.cpp` 文件；文件目前只保留练习说明，你把代码写进去即可。

### 在仓库根目录编译

根目录构建会给目标名前面加上模块名：

```text
study/01-basics/code/03_image_properties.cpp
                 ↓ 目标名 = 目录名(把 - 换成 _) + 文件名
.\build.ps1 01_basics_03_image_properties -Run
```

规则：

- 目标名 = `<目录名下划线化>_<文件名>`，例如 `04_feature_detection_03_sift`
- 一个 `.cpp` 对应一个可执行文件
- 程序运行时的工作目录是仓库根目录，所以教程中的素材和 `output/` 路径可以直接使用
- 根目录的 `.\build.ps1 -List` 会同时列出 `src/` 和 `study/` 的全部目标

### 在单元目录内编译

每个模块目录都有自己的 `CMakeLists.txt` 和 `build.ps1`，可以直接进入该目录：

```powershell
cd study/01-basics
.\build.ps1 -List
.\build.ps1 03_image_properties -Run
```

单元内构建的目标名只使用 `.cpp` 文件名。也可以手动使用 CMake：

```powershell
cmake -S . -B build -G "Visual Studio 16 2019" -A x64 -DOpenCV_DIR=E:/opencv/cmake/opencv4
cmake --build build --config Release --target 03_image_properties
```

预创建的 `.cpp` 文件目前只保留注释说明；在你写入 `main()` 之前直接构建会出现链接器缺少入口点，这是正常的。

## 本机可用的 OpenCV 模块

`E:\opencv` 是静态构建，除了常规模块，还包含 contrib：

```text
xfeatures2d  SURF 等（本机构建未启用 nonfree，SURF 会抛异常；SIFT 在 features2d 主模块，可用）
ximgproc     导向滤波、边缘保持、细化、超像素
stitching    图像拼接
tracking     MOSSE / KCF / CSRT 目标跟踪
optflow      DIS / DeepFlow 光流
bgsegm       GMG、CNT 等背景减除
xphoto       白平衡、去噪、色调映射
```

已经写进 `CMakeLists.txt` 的 `find_package` 组件列表里，`#include <opencv2/xfeatures2d.hpp>` 就能用。

## 可用素材

```text
assets/sample.jpg         通用彩色图
assets/butterfly.jpg      纹理丰富，适合特征检测
assets/baboon.jpg         细节多，适合滤波/压缩对比
assets/box.png            目标物体
assets/box_in_scene.png   含目标的场景图
assets/chessboard.png     棋盘格，适合标定/角点
assets/sudoku.png         文档类图像，适合透视矫正
assets/calib_left01.jpg   标定图
```

生成的图片统一写到 `output/`（程序会自动创建）。
