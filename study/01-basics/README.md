# 01 · C++ OpenCV 基础操作

- 教程：<https://www.runoob.com/opencv/cpp-opencv-basic.html>
- 本地离线版：[教程原文.md](教程原文.md)（完整抓取，断网可读）
- 独立构建：[`CMakeLists.txt`](CMakeLists.txt) + [`build.ps1`](build.ps1)
- 难度：★☆☆☆☆
- 与本仓库的关系：`src/00`～`src/03` 已经覆盖了大部分内容，这里用来**查漏补缺 + 换素材复现**。

## 目标清单

- [ ] 用 `imread` 的三种 flag（彩色 / 灰度 / 原样带 alpha）读同一张图，对比 `channels()`
- [ ] 打印 `rows`、`cols`、`channels()`、`type()`、`depth()`、`elemSize()`、`step[0]`
- [ ] 用 `at<Vec3b>`、`ptr<Vec3b>`、迭代器三种方式遍历像素，比较可读性和速度
- [ ] 用 `resize` 的四种插值方式（`INTER_NEAREST` / `LINEAR` / `CUBIC` / `AREA`）放大缩小同一张图
- [ ] 用 `getRotationMatrix2D` + `warpAffine` 旋转任意角度，并让整张图都留在画布内
- [ ] 用 `flip` 做水平、垂直、双向翻转
- [ ] 用 `getAffineTransform`（3 点）和 `getPerspectiveTransform`（4 点）各做一次变换
- [ ] 做 BGR → 灰度 / HSV，并用 `split` + `merge` 单独改一个通道再合并

## 关键 API

| API | 用途 | 注意 |
|---|---|---|
| `imread(path, flag)` | 读图 | 失败返回空 `Mat`，必须 `empty()` 检查 |
| `imshow(name, mat)` | 显示 | 名称用 ASCII，中文会乱码 |
| `imwrite(path, mat)` | 保存 | 返回 `bool`，要检查 |
| `Mat(rows, cols, type, Scalar)` | 创建图 | **先 rows 后 cols** |
| `setTo(Scalar)` | 整图填充 | `Scalar` 是 BGR 顺序 |
| `resize` | 缩放 | 缩小优先 `INTER_AREA` |
| `warpAffine` | 仿射 | 输出尺寸要和画布匹配 |
| `cvtColor` | 颜色空间 | `COLOR_BGR2GRAY` 要 3 通道输入 |
| `split` / `merge` | 通道拆分/合并 | 拆出来是 `vector<Mat>` |

## 动手任务

1. 读 `assets/sample.jpg`，生成 4 种插值的缩放结果，拼成 2×2 网格存到 `output/01_resize_grid.png`
2. 把 `assets/butterfly.jpg` 旋转 30°，要求四个角都不被裁掉（需要先算旋转后的外接矩形，再用 `warpAffine` 输出更大画布）
3. 对 `assets/sudoku.png` 做一次 HSV 转换，把 H 通道单独保存成灰度图，观察能看出什么

## 常见坑

- `Mat(480, 640, ...)` 是 `rows=480`（高）、`cols=640`（宽），和 `Size(width, height)` 顺序相反
- `image.at<Vec3b>(y, x)` 是**先行后列**，写反不会报错但会越界或取错像素
- `warpAffine` 的第三个参数是 2×3 矩阵，必须 6 个数；只写 5 个会静默填充，导致图像被拉变形
- 旋转后图像边缘会出现黑角，这是正常的；要保留全部内容得加大输出尺寸

## 代码放这里

本单元的示例文件已经预创建在 `code/` 目录中；文件目前只保留练习说明，你负责把教程代码写进去：

```text
study/01-basics/code/01_read_display.cpp
study/01-basics/code/02_save_image.cpp
study/01-basics/code/03_image_properties.cpp
study/01-basics/code/04_pixel_access.cpp
study/01-basics/code/05_color_space.cpp
study/01-basics/code/06_crop_resize.cpp
study/01-basics/code/07_clone_draw.cpp
study/01-basics/code/08_geometric_transform.cpp
```

### 在本目录编译

```powershell
.\build.ps1 -List
.\build.ps1 01_read_display -Run
```

也可以手动使用本目录的 `CMakeLists.txt`：

```powershell
cmake -S . -B build -G "Visual Studio 16 2019" -A x64 -DOpenCV_DIR=E:/opencv/cmake/opencv4
cmake --build build --config Release --target 01_read_display
```

> 运行时脚本会自动把工作目录切换到仓库根目录，所以教程中的 `study/.../assets/` 和 `output/` 路径可以直接使用。
