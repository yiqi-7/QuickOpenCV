// ============================================================================
// 练习 06：1. 图像滤波
// 对应教程：study/02-image-operator/教程原文.md
// 建议文件名：study/02-image-operator/code/01_mean_filter.cpp
//
// 本课要练的 OpenCV API
//   waitKey、destroyAllWindows
//
// 动手步骤
//   1. 按教程原文里的代码块自己敲一遍实现（不要复制粘贴，先写后对照）
//   2. 需要素材时用 study/02-image-operator/assets/ 下的文件（路径要写全，从仓库根目录算起）
//   3. 运行：.\build.ps1 02_image_operator_01_mean_filter -Run
//   4. 结果文件统一写回仓库根目录的 output/ 目录
//
// 验收
//   程序能编译运行，且 1. 图像滤波 的效果能在窗口里看到
// ============================================================================

#include <opencv2/opencv.hpp>
#include <iostream>

using namespace cv;
using namespace std;

int main()
{
    // TODO: 按教程原文完成本练习。
    cv::Mat src = cv::imread("study/02-image-operator/assets/image.jpg", cv::IMREAD_GRAYSCALE);
    if (src.empty()) {
        cout << "图片打开失败" << endl;
        return -1;
    }

    cv::Mat dst;
    cv::blur(src,dst, cv::Size(5, 5)); // 3x3的均值滤波

    imshow("Original Image", src);
    imshow("Blur Image", dst);
    waitKey(0);
    destroyAllWindows();

    return 0;
}
