# 09 · C++ OpenCV 性能优化

- 教程：<https://www.runoob.com/opencv/cpp-opencv-performance-optimization.html>
- 本地离线版：[教程原文.md](教程原文.md)（完整抓取，断网可读）
- 独立构建：[`CMakeLists.txt`](CMakeLists.txt) + [`build.ps1`](build.ps1)
- 难度：★★★★☆
- 目的：同样的功能，让程序从“能跑”变成“跑得快”。这一课的收益来自**测量**，不是猜。

## 目标清单

### 先学会测量

- [ ] `getTickCount()` / `getTickFrequency()` 计算耗时（秒）
- [ ] 用 `cv::TickMeter` 更规范地计时
- [ ] 用 `std::chrono::high_resolution_clock` 对照验证
- [ ] 至少测 3 次取平均，避免第一次的缓存预热影响结论

### 常见性能杀手

- [ ] 不必要的 `clone()` / 拷贝：传 `const Mat&` 而不是 `Mat`
- [ ] 在循环里反复 `create` 同尺寸 `Mat`（应提前分配复用）
- [ ] 在循环里用 `image.at<Vec3b>(y, x)` 而不是 `ptr<Vec3b>(y)`
- [ ] 每帧都做 `cvtColor` 往返（BGR→灰度→BGR）
- [ ] 对大图做全尺寸处理，但只关心一小块（先用 ROI）
- [ ] 在 Release 下测，Debug 的数字没有参考价值

### 加速手段

- [ ] `LUT` 查表代替逐像素 `saturate_cast` 运算
- [ ] `cv::parallel_for_` 把循环并行化
- [ ] `UMat` + `setUseOpenCL(true)`，检查 `haveOpenCL()` 与 `useOpenCL()`
- [ ] 处理前先 `resize` 到小尺寸，处理完再放回原尺寸
- [ ] IPP/OpenCL 是否启用（本机静态库带 `ippicv`，默认已开启）
- [ ] 把“每帧都算”的常量计算提到循环外

## 关键 API

| API | 用途 | 注意 |
|---|---|---|
| `getTickCount` / `getTickFrequency` | 计时 | 相除得到秒 |
| `TickMeter` | 计时器 | `start` / `stop` / `getTimeSec` |
| `LUT` | 查表 | 表必须是 256 项 |
| `parallel_for_` | 并行 | 注意线程安全，别共享写 |
| `UMat` | GPU/加速后端 | 需要设备支持 OpenCL |
| `useOptimized()` | 是否启用优化 | 默认 true |
| `setNumThreads(n)` | 控制线程数 | 影响所有并行算法 |

## 动手任务

1. 写一个基准测试：对 `assets/baboon.jpg` 分别用 `at` 和 `ptr` 遍历做同样的亮度调整，打印两种方式的耗时
2. 用 `LUT` 重写同一段亮度调整，和上面两种对比
3. 记录 `setNumThreads(1)` 与 `setNumThreads(0)`（自动）下 Canny 的耗时差异
4. 用 `TickMeter` 给 `src/06` 的 MOG2 处理加计时，看每帧耗时是否超过 33ms（30fps 的上限）

## 常见坑

- 在 Debug 配置下测性能，结论完全失真；一定要用 `-Config Release`
- 第一次调用某个函数会包含库的初始化开销，测试时要先跑一次“热身”
- `UMat` 混用 `Mat` 会触发隐式上传/下载，反而更慢；要么全程 `UMat`，要么不用
- `parallel_for_` 里修改共享变量会产生数据竞争，结果随机出错
- 计时精度别用 `clock()`，它测的是 CPU 时间，不是墙钟时间

## 代码放这里

本单元的示例文件已经预创建在 `code/` 目录中；文件目前只保留练习说明，你负责把教程代码写进去：

```text
study/09-performance/code/01_opencl.cpp
study/09-performance/code/02_parallel.cpp
```

### 在本目录编译

```powershell
.\build.ps1 -List
.\build.ps1 01_opencl -Run
```

也可以手动使用本目录的 `CMakeLists.txt`：

```powershell
cmake -S . -B build -G "Visual Studio 16 2019" -A x64 -DOpenCV_DIR=E:/opencv/cmake/opencv4
cmake --build build --config Release --target 01_opencl
```

> 运行时脚本会自动把工作目录切换到仓库根目录，所以教程中的 `study/.../assets/` 和 `output/` 路径可以直接使用。
