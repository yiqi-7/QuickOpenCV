// ============================================================================
// 练习 08：3. 图像阈值化
// 对应教程：study/02-image-operator/教程原文.md
// 建议文件名：study/02-image-operator/code/05_threshold.cpp
//
// 本课要练的 OpenCV API
//   cvtColor、waitKey、destroyAllWindows
//
// 动手步骤
//   1. 按教程原文里的代码块自己敲一遍实现（不要复制粘贴，先写后对照）
//   2. 需要素材时用 study/02-image-operator/assets/ 下的文件（路径要写全，从仓库根目录算起）
//   3. 运行：.\build.ps1 02_image_operator_05_threshold -Run
//   4. 结果文件统一写回仓库根目录的 output/ 目录
//
// 验收
//   程序能编译运行，且 3. 图像阈值化 的效果能在窗口里看到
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

    Mat binaryImage;
    threshold(grayImage, binaryImage, 127, 255,
    THRESH_BINARY);

    imshow("Original Image", image);
    imshow("Binary Image", binaryImage);
    waitKey(0);
    destroyAllWindows();

    return 0;
}
