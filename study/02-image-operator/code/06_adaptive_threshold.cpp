// ============================================================================
// 练习 06：3. 图像阈值化
// 对应教程：study/02-image-operator/教程原文.md
// 建议文件名：study/02-image-operator/code/06_adaptive_threshold.cpp
//
// 这是可编译的练习框架，不包含教程实现代码。请根据教程原文自己完成 TODO。
// 动手步骤：
//   1. 使用 study/02-image-operator/assets/ 下的素材
//   2. 编译运行：.\build.ps1 02_image_operator_06_adaptive_threshold -Run
//   3. 输出写入仓库根目录 output/
// ============================================================================

#include <opencv2/opencv.hpp>
#include <iostream>

using namespace cv;
using namespace std;

int main()
{
    Mat image = cv::imread("study/02-image-operator/assets/test.jpg");
    if (image.empty()) {
        cout << "无法加载图像" << endl;
        return -1;
    }
    
    // 转化为灰度图像
    Mat grayImage;
    cvtColor(image, grayImage, COLOR_BGR2GRAY); 

    Mat adaptiveBinaryImage;
    adaptiveThreshold(grayImage, adaptiveBinaryImage, 255, ADAPTIVE_THRESH_MEAN_C, THRESH_BINARY, 11, 2);

    imshow("Original Image", image);
    imshow("Adaptive Image", adaptiveBinaryImage);
    waitKey(0);
    destroyAllWindows();

    return 0;
}