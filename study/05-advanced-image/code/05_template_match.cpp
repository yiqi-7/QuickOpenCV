// ============================================================================
// 练习 30：模板匹配
// 对应教程：study/05-advanced-image/教程原文.md
// 建议文件名：study/05-advanced-image/code/05_template_match.cpp
//
// 本课要练的 OpenCV API
//   matchTemplate、waitKey
//
// 动手步骤
//   1. 按教程原文里的代码块自己敲一遍实现（不要复制粘贴，先写后对照）
//   2. 需要素材时用 study/05-advanced-image/assets/ 下的文件（路径要写全，从仓库根目录算起）
//   3. 运行：.\build.ps1 05_advanced_image_05_template_match -Run
//   4. 结果文件统一写回仓库根目录的 output/ 目录
//
// 验收
//   程序能编译运行，且 模板匹配 的效果能在窗口里看到
// ============================================================================

#include <opencv2/opencv.hpp>
#include <iostream>

using namespace cv;
using namespace std;

int main()
{
    Mat image = imread("study/05-advanced-image/assets/scene.jpg");
    Mat temp = imread("study/05-advanced-image/assets/template.jpg");
    if (image.empty() || temp.empty()) {
        cout << "图片加载错误" << endl;
        return -1;
    }

    Mat result;
    matchTemplate(image, temp, result, TM_CCOEFF_NORMED);

    // 找到最佳匹配位置
    double minVal, maxVal;
    Point minLoc, maxLoc;
    minMaxLoc(result, &minVal, &maxVal, &minLoc, &maxLoc);

    // 绘制矩形框
    rectangle(image, maxLoc, Point(maxLoc.x + temp.cols, maxLoc.y + temp.rows), Scalar(0, 255, 0), 2);

    imshow("Template Matching", image);
    waitKey(0);

    return 0;
}
