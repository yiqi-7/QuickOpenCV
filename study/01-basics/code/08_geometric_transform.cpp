// ============================================================================
// 练习 05：8. 图像的几何变换
// 对应教程：study/01-basics/教程原文.md
// 建议文件名：study/01-basics/code/08_geometric_transform.cpp
//
// 本课要练的 OpenCV API
//   getRotationMatrix2D、warpAffine、waitKey、destroyAllWindows
//
// 动手步骤
//   1. 按教程原文里的代码块自己敲一遍实现（不要复制粘贴，先写后对照）
//   2. 需要素材时用 study/01-basics/assets/ 下的文件（路径要写全，从仓库根目录算起）
//   3. 运行：.\build.ps1 01_basics_08_geometric_transform -Run
//   4. 结果文件统一写回仓库根目录的 output/ 目录
//
// 验收
//   程序能编译运行，且 8. 图像的几何变换 的效果能在窗口里看到
// ============================================================================

#include <opencv2/opencv.hpp>
#include <iostream>

using namespace cv;
using namespace std;

int main()
{
    Mat image = imread("study/01-basics/assets/test.jpg");
    if (image.empty()) {
        cout << "加载图片失败" << endl;
        return -1;
    }

    Mat rotatedImage;
    // 旋转中心
    Point2f center(image.cols / 2, image.rows / 2);
    double angle = 45; // 旋转角度
    double scale = 1.0;  // 缩放比例
    Mat rotationMatrix = getRotationMatrix2D(center, angle, scale);

    warpAffine(image, rotatedImage, rotationMatrix, image.size());

    // 显示图片 
    imshow("Origianl Image", image);
    imshow("Rotated Image", rotatedImage);
    waitKey(0);
    destroyAllWindows();

    return 0;
}
