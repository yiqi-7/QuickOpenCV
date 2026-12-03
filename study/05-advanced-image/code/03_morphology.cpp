// ============================================================================
// 练习 28：形态学操作
// 对应教程：study/05-advanced-image/教程原文.md
// 建议文件名：study/05-advanced-image/code/03_morphology.cpp
//
// 本课要练的 OpenCV API
//   cvtColor、getStructuringElement、morphologyEx、waitKey
//
// 动手步骤
//   1. 按教程原文里的代码块自己敲一遍实现（不要复制粘贴，先写后对照）
//   2. 需要素材时用 study/05-advanced-image/assets/ 下的文件（路径要写全，从仓库根目录算起）
//   3. 运行：.\build.ps1 05_advanced_image_03_morphology -Run
//   4. 结果文件统一写回仓库根目录的 output/ 目录
//
// 验收
//   程序能编译运行，且 形态学操作 的效果能在窗口里看到
// ============================================================================

#include <opencv2/opencv.hpp>
#include <iostream>

using namespace cv;
using namespace std;

int main()
{
    Mat image = imread("study/05-advanced-image/03_morphology/object.image");
    if (image.empty()) {
        cout << "图片加载错误" << endl;
        return -1;
    }

    Mat gray;
    cvtColor(image, gray, COLOR_BGR2GRAY);
    Mat binary;
    threshold(gray, binary, 0, 255, THRESH_BINARY_INV + THRESH_OTSU);

    // 定义核
    Mat kernel = getStructuringElement(MORPH_RECT, Size(5, 5));

    // 开运算
    Mat opened;
    morphologyEx(binary, opened, MORPH_OPEN, kernel);

    // 闭运算
    Mat closed;
    morphologyEx(binary, closed, MORPH_CLOSE, kernel);

    imshow("Origianl Binary", binary);
    imshow("Opened Image", opened);
    imshow("Closed Image", closed);
    waitKey(0);

    return 0;
}
