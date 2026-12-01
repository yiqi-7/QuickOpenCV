// ============================================================================
// 练习 09：4. 形态学操作
// 对应教程：study/02-image-operator/教程原文.md
// 建议文件名：study/02-image-operator/code/07_morphology.cpp
//
// 本课要练的 OpenCV API
//   cvtColor、getStructuringElement、waitKey、destroyAllWindows
//
// 动手步骤
//   1. 按教程原文里的代码块自己敲一遍实现（不要复制粘贴，先写后对照）
//   2. 需要素材时用 study/02-image-operator/assets/ 下的文件（路径要写全，从仓库根目录算起）
//   3. 运行：.\build.ps1 02_image_operator_07_morphology -Run
//   4. 结果文件统一写回仓库根目录的 output/ 目录
//
// 验收
//   程序能编译运行，且 4. 形态学操作 的效果能在窗口里看到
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

    // 二值化
    Mat binaryImage;
    threshold(grayImage, binaryImage, 127, 255,
    THRESH_BINARY);

    // 腐蚀操作 
    Mat erodedImage;
    Mat kernel = getStructuringElement(MORPH_RECT, Size(5, 5));
    erode(binaryImage, erodedImage, kernel);

    // 膨胀操作
    Mat dilatedImage;
    dilate(binaryImage, dilatedImage, kernel);

    imshow("Original Image", image);
    imshow("Binary Image", binaryImage);
    imshow("Eroded Image", erodedImage);
    imshow("Dilated Image", dilatedImage);
    waitKey(0);
    destroyAllWindows();

    return 0;
}
