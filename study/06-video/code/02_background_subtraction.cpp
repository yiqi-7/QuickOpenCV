// ============================================================================
// 练习 32：视频背景减除
// 对应教程：study/06-video/教程原文.md
// 建议文件名：study/06-video/code/02_background_subtraction.cpp
//
// 本课要练的 OpenCV API
//   createBackgroundSubtractorMOG2、waitKey、destroyAllWindows
//
// 动手步骤
//   1. 按教程原文里的代码块自己敲一遍实现（不要复制粘贴，先写后对照）
//   2. 需要素材时用 study/06-video/assets/ 下的文件（路径要写全，从仓库根目录算起）
//   3. 运行：.\build.ps1 06_video_02_background_subtraction -Run
//   4. 结果文件统一写回仓库根目录的 output/ 目录
//
// 验收
//   程序能编译运行，且 视频背景减除 的效果能在窗口里看到
// ============================================================================

#include <opencv2/opencv.hpp>
#include <iostream>

using namespace cv;
using namespace std;

// Canny提取摄像头并显示边缘图
int CannyCapture()
{
   VideoCapture cap(0);

    if (!cap.isOpened()) {
        std::cerr <<"无法打开摄像头" << endl; 
        return -1;
    }

    Mat frame;
    while (true) {
        cap >> frame; // 读取下一帧
        if (frame.empty()) break; 

        Mat edges;
        Canny(frame, edges, 100, 200);
    
        imshow("Edges", edges);

        // 等待30ms，如果有按下esc则可以退出
        if (waitKey(30) == 27) break;
    }

    return 0;
}

int main()
{
    VideoCapture cap(0);
    if (!cap.isOpened()) {
        std::cerr <<"无法打开摄像头" << endl; 
        return -1;
    }

    // 背景减除器
    /*
    Ptr<BackgroundSubtractorMOG2> createBackgroundSubtractorMOG2(
    int history = 500, //历史帧参数，越大更新越慢

    double varThreshold = 16, //判断像素是否符合背景模型的阈值，越大越容易判断像素为背景，对运动不敏感

    bool detectShadows = true // 检测是否是阴影，false表示关闭阴影检测
);
    */
    Ptr<BackgroundSubtractor> bgSubtractor = createBackgroundSubtractorMOG2();


    Mat frame, fgMask;
    while (true) {
        cap >> frame; // 读取下一帧
        if (frame.empty()) break; 

        // 背景减除, 得到前景掩码fgMask
        /*
            void apply(
            InputArray image,     // 输入视频帧
            OutputArray fgmask,   // 输出前景掩码帧
            double learningRate = -1    // 背景模型学习率

            -1	自动确定学习率（默认）
            0	不更新背景模型
            0.01	以较小的学习率更新背景
            1	根据当前帧重新初始化模型
        );
        */
        bgSubtractor->apply(frame, fgMask);

        imshow("Frame", frame);
        imshow("Foregound Mask", fgMask);

        // 等待30ms，如果有按下esc则可以退出
        if (waitKey(30) == 27) break;
    }

    cap.release();
    destroyAllWindows();

    return 0;
}