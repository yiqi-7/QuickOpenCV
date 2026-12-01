// ============================================================================
// 练习 02：1. 图像滤波
// 对应教程：study/02-image-operator/教程原文.md
// 建议文件名：study/02-image-operator/code/02_gaussian_filter.cpp
//
// 这是可编译的练习框架，不包含教程实现代码。请根据教程原文自己完成 TODO。
// 动手步骤：
//   1. 使用 study/02-image-operator/assets/ 下的素材
//   2. 编译运行：.\build.ps1 02_image_operator_02_gaussian_filter -Run
//   3. 输出写入仓库根目录 output/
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
    cv::GaussianBlur(src,dst, cv::Size(5, 5), 0); // 5x5的高斯滤波

    imshow("Original Image", src);
    imshow("Gaussian Image", dst);
    waitKey(0);
    destroyAllWindows();

    return 0;
}
