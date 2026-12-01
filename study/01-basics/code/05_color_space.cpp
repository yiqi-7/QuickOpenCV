// ============================================================================
// 练习 02：5. 图像颜色空间转换
// 对应教程：study/01-basics/教程原文.md
// 建议文件名：study/01-basics/code/05_color_space.cpp
//
// 本课要练的 OpenCV API
//   cvtColor、waitKey、destroyAllWindows
//
// 动手步骤
//   1. 按教程原文里的代码块自己敲一遍实现（不要复制粘贴，先写后对照）
//   2. 需要素材时用 study/01-basics/assets/ 下的文件（路径要写全，从仓库根目录算起）
//   3. 运行：.\build.ps1 01_basics_05_color_space-Run
//   4. 结果文件统一写回仓库根目录的 output/ 目录
//
// 验收
//   程序能编译运行，且 5. 图像颜色空间转换 的效果能在窗口里看到
// ============================================================================

#include <opencv2/opencv.hpp>
#include <iostream>
#include <filesystem>

using namespace cv;
using namespace std;

int main(int argc, char** argv)
{
    (void)argc;
    (void)argv;

    // TODO: 按上面的步骤自己实现。可以随时翻 study/01-basics/教程原文.md 对照。
    Mat image = imread("study/01-basics/assets/test.jpg");
    if (image.empty()) {
        cout << "加载图片失败" << endl;
        return -1;
    }

    // 转化为灰度图片
    Mat grayImage;
    cvtColor(image, grayImage, COLOR_BGR2GRAY);

    // 显示灰度图片
    imshow("Gray Image", grayImage);
    waitKey(0);
    destroyAllWindows();

    return 0;
}
