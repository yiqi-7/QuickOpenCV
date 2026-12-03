// ============================================================================
// 练习 29：直方图处理
// 对应教程：study/05-advanced-image/教程原文.md
// 建议文件名：study/05-advanced-image/code/04_histogram.cpp
//
// 本课要练的 OpenCV API
//   cvtColor、equalizeHist、waitKey
//
// 动手步骤
//   1. 按教程原文里的代码块自己敲一遍实现（不要复制粘贴，先写后对照）
//   2. 需要素材时用 study/05-advanced-image/assets/ 下的文件（路径要写全，从仓库根目录算起）
//   3. 运行：.\build.ps1 05_advanced_image_04_histogram -Run
//   4. 结果文件统一写回仓库根目录的 output/ 目录
//
// 验收
//   程序能编译运行，且 直方图处理 的效果能在窗口里看到
// ============================================================================

#include <opencv2/opencv.hpp>
#include <iostream>

using namespace cv;
using namespace std;

int main()
{
    Mat image = imread("study/05-advanced-image/assets/low_contrast.jpg");
    if (image.empty()) {
        cout << "打开文件失败" << endl;
        return -1;
    }

    Mat gray;
    cvtColor(image, gray, COLOR_BGR2GRAY);

    // 直方图均衡化 
    Mat equalied;
    equalizeHist(gray, equalied);

    imshow("Origianl Image", gray);
    imshow("Equalied Image", equalied);
    waitKey(0);
   
    return 0;
}
