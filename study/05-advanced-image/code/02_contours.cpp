// ============================================================================
// 练习 27：轮廓检测
// 对应教程：study/05-advanced-image/教程原文.md
// 建议文件名：study/05-advanced-image/code/02_contours.cpp
//
// 本课要练的 OpenCV API
//   cvtColor、findContours、drawContours、waitKey
//
// 动手步骤
//   1. 按教程原文里的代码块自己敲一遍实现（不要复制粘贴，先写后对照）
//   2. 需要素材时用 study/05-advanced-image/assets/ 下的文件（路径要写全，从仓库根目录算起）
//   3. 运行：.\build.ps1 05_advanced_image_02_contours -Run
//   4. 结果文件统一写回仓库根目录的 output/ 目录
//
// 验收
//   程序能编译运行，且 轮廓检测 的效果能在窗口里看到
// ============================================================================

#include <opencv2/opencv.hpp>
#include <iostream>

using namespace cv;
using namespace std;

int main()
{
    Mat image = imread("study/05-advanced-image/assets/objects.jpg");
    if (image.empty()) {
        cout << "图片加载错误" << endl;
        return -1;
    }

    Mat gray;
    cvtColor(image, gray, COLOR_BGR2GRAY);

    Mat binary;
    threshold(gray, binary, 0, 255, THRESH_BINARY_INV + THRESH_OTSU);

    // 查找轮廓
    vector<vector<Point>> contours; // 存储轮廓点
    vector<Vec4i> hierarchy; // 存储轮廓层级关系
    findContours(binary, contours, hierarchy, RETR_TREE, CHAIN_APPROX_SIMPLE);

    // 绘制轮廓 
    Mat result = Mat::zeros(image.size(), CV_8UC3); // 创建黑色画布
    for (size_t i = 0; i < contours.size(); i++) {
        drawContours(result, contours, i, Scalar(0, 255, 0), 2); // 在画布上画出轮廓来
    }

    imshow("Contours", result);
    waitKey(0);

    return 0;
}
