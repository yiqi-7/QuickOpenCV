// ============================================================================
// 练习 14：**主要功能**
// 对应教程：study/03-basic-modules/教程原文.md
// 建议文件名：study/03-basic-modules/code/04_videoio.cpp
//
// 本课要练的 OpenCV API
//   waitKey、destroyAllWindows
//
// 动手步骤
//   1. 按教程原文里的代码块自己敲一遍实现（不要复制粘贴，先写后对照）
//   2. 需要素材时用 study/03-basic-modules/assets/ 下的文件（路径要写全，从仓库根目录算起）
//   3. 运行：.\build.ps1 03_basic_modules_04_videoio -Run
//   4. 结果文件统一写回仓库根目录的 output/ 目录
//
// 验收
//   程序能编译运行，且 **主要功能** 的效果能在窗口里看到
// ============================================================================

#include <opencv2/opencv.hpp>
#include <iostream>

using namespace cv;
using namespace std;

int main()
{
    VideoCapture cap(0);
    if (!cap.isOpened()) return -1; 

    Mat frame;
    while (true) {
        cap >> frame;
        if (frame.empty()) {
            cout << "摄像头打开失败" << endl;
            break;
        }
        
        // 显示帧
        imshow("Camera Feed", frame); 

        // 按下esc退出
        if (waitKey(30) == 27) break;
    }

    // 释放摄像头
    cap.release();
    destroyAllWindows();

    return 0;
}
