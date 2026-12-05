// ============================================================================
// 练习 49：使用 OpenCL 加速
// 对应教程：study/09-performance/教程原文.md
// 建议文件名：study/09-performance/code/01_opencl.cpp
//
// 本课要练的 OpenCV API
//   setUseOpenCL、copyTo、GaussianBlur、waitKey
//
// 动手步骤
//   1. 按教程原文里的代码块自己敲一遍实现（不要复制粘贴，先写后对照）
//   2. 需要素材时用 study/09-performance/assets/ 下的文件（路径要写全，从仓库根目录算起）
//   3. 运行：.\build.ps1 09_performance_01_opencl -Run
//   4. 结果文件统一写回仓库根目录的 output/ 目录
//
// 验收
//   程序能编译运行，且 使用 OpenCL 加速 的效果能在窗口里看到
// ============================================================================

#include <opencv2/opencv.hpp>
#include <opencv2/core/ocl.hpp>
#include <iostream>

using namespace cv;
using namespace std;

int main()
{
    cv::ocl::setUseOpenCL(true); // 启用OpenCL加速
    cv::UMat src, dst; 
    cv::imread("study/09-performance/assets/image.jpg").copyTo(src);

    cv::GaussianBlur(src, dst, cv::Size(5, 5), 0);
    cv::imshow("Blurred Image", dst);
    cv::waitKey(0);
    return 0;
}
