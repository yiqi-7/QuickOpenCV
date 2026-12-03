// ============================================================================
// 练习 12：**主要功能**
// 对应教程：study/03-basic-modules/教程原文.md
// 建议文件名：study/03-basic-modules/code/02_imgproc.cpp
//
// 本课要练的 OpenCV API
//   cvtColor、GaussianBlur、waitKey
//
// 动手步骤
//   1. 按教程原文里的代码块自己敲一遍实现（不要复制粘贴，先写后对照）
//   2. 需要素材时用 study/03-basic-modules/assets/ 下的文件（路径要写全，从仓库根目录算起）
//   3. 运行：.\build.ps1 03_basic_modules_02_imgproc -Run
//   4. 结果文件统一写回仓库根目录的 output/ 目录
//
// 验收
//   程序能编译运行，且 **主要功能** 的效果能在窗口里看到
// ============================================================================

#include <opencv2/imgproc.hpp>
#include <opencv2/highgui.hpp>

using namespace cv;
using namespace std;

int main()
{
    cv::Mat image = imread("study/03-basic-modules/assets/test.jpg");
    if (image.empty()) return -1;

    // 转化为灰度图
    cv::Mat grayImage;
    cvtColor(image, grayImage, COLOR_BGR2GRAY); 

    // 高斯滤波
    cv::Mat gaussianImage; 
    GaussianBlur(image, gaussianImage, Size(5, 5), 0);

    imshow("Original Image", image);
    imshow("Gaussin Image", gaussianImage);

    waitKey(0);
    destroyAllWindows();

    return 0;
}
