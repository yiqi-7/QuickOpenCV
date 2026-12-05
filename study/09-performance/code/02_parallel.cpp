// ============================================================================
// 练习 50：多线程处理
// 对应教程：study/09-performance/教程原文.md
// 建议文件名：study/09-performance/code/02_parallel.cpp
//
// 本课要练的 OpenCV API
//   parallelFunction、Range
//
// 动手步骤
//   1. 按教程原文里的代码块自己敲一遍实现（不要复制粘贴，先写后对照）
//   2. 需要素材时用 study/09-performance/assets/ 下的文件（路径要写全，从仓库根目录算起）
//   3. 运行：.\build.ps1 09_performance_02_parallel -Run
//   4. 结果文件统一写回仓库根目录的 output/ 目录
//
// 验收
//   程序能编译运行，且 多线程处理 的效果能在窗口里看到
// ============================================================================

#include <opencv2/opencv.hpp>
#include <opencv2/core/utility.hpp>
#include <iostream>

using namespace cv;
using namespace std;

void parallelFunction(const cv::Range& range) {
    for (int i = range.start; i < range.end; ++i) {
        std::cout << i << std::endl; 
    }
}

int main()
{
    cv::parallel_for_(cv::Range(0, 100), parallelFunction);
    return 0;
}
