// ============================================================================
// 练习 04：7. 图像的复制与克隆
// 对应教程：study/01-basics/教程原文.md
// 建议文件名：study/01-basics/code/07_clone_draw.cpp
//
// 本课要练的 OpenCV API
//   waitKey、destroyAllWindows
//
// 动手步骤
//   1. 按教程原文里的代码块自己敲一遍实现（不要复制粘贴，先写后对照）
//   2. 需要素材时用 study/01-basics/assets/ 下的文件（路径要写全，从仓库根目录算起）
//   3. 运行：.\build.ps1 01_basics_07_clone_draw-Run
//   4. 结果文件统一写回仓库根目录的 output/ 目录
//
// 验收
//   程序能编译运行，且 7. 图像的复制与克隆 的效果能在窗口里看到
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

    Mat image = imread("study/01-basics/assets/test.jpg");
    if (image.empty()) {
        cout << "加载图片失败" << endl;
        return -1;
    }

    // 复制图像 
    Mat copyImage = image.clone();

    // 修改复制的图像  在复制的图片上面修改
    circle(copyImage, Point(100, 100), 50, Scalar(0, 255, 0)); 

    // 拷贝的图片修改并不会修改原图片

    imshow("Original Image", image);
    imshow("Copyed Image", copyImage);
    waitKey(0);
    destroyAllWindows();

    return 0;
}
