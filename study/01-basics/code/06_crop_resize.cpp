// ============================================================================
// 练习 03：6. 图像的裁剪与缩放
// 对应教程：study/01-basics/教程原文.md
// 建议文件名：study/01-basics/code/06_crop_resize.cpp
//
// 本课要练的 OpenCV API
//   waitKey、destroyAllWindows
//
// 动手步骤
//   1. 按教程原文里的代码块自己敲一遍实现（不要复制粘贴，先写后对照）
//   2. 需要素材时用 study/01-basics/assets/ 下的文件（路径要写全，从仓库根目录算起）
//   3. 运行：.\build.ps1 01_basics_06_crop_resize-Run
//   4. 结果文件统一写回仓库根目录的 output/ 目录
//
// 验收
//   程序能编译运行，且 6. 图像的裁剪与缩放 的效果能在窗口里看到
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

    Rect roi(100, 100, 200, 200);
    Mat croppedImage = image(roi); // 裁剪图片 

    Mat resizeImage;
    resize(image, resizeImage, Size(400, 400)); // 直接resize

    // 显示图片
    imshow("cropped Image", croppedImage);
    imshow("resize Image", resizeImage);
    waitKey(0);
    destroyAllWindows();

    return 0;
}
