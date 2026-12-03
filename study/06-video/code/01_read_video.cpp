// ============================================================================
// 练习 31：读取视频文件（VideoCapture）
// 对应教程：study/06-video/教程原文.md
// 建议文件名：study/06-video/code/01_read_video.cpp
//
// 本课要练的 OpenCV API
//   见教程原文中的代码块
//
// 动手步骤
//   1. 按教程原文里的代码块自己敲一遍实现（不要复制粘贴，先写后对照）
//   2. 需要素材时用 study/06-video/assets/ 下的文件（路径要写全，从仓库根目录算起）
//   3. 运行：.\build.ps1 06_video_01_read_video -Run
//   4. 结果文件统一写回仓库根目录的 output/ 目录
//
// 验收
//   程序能编译运行，且 读取视频文件（VideoCapture） 的效果能在窗口里看到
// ============================================================================

#include <opencv2/opencv.hpp>
#include <iostream>

using namespace cv;
using namespace std;

// 打开视频文件
int OpenVideo()
{
    VideoCapture cap("study/06-video/assets/example.mp4");

    if (!cap.isOpened()) {
        std::cerr <<"无法打开视频文件" << endl; 
        return -1;
    }

    Mat frame;
    while (true) {
        cap >> frame; // 读取下一帧
        if (frame.empty()) break; 

        // 显示当前帧
        imshow("Video", frame);

        // 等待30ms，如果有按下esc则可以退出
        if (waitKey(30) == 27) break;
    }

    // 释放VideoCapture对象和关闭窗口
    cap.release();
    destroyAllWindows();

    return 0;
}

// 保存视频到文件中
int StoreVideo()
{
    VideoCapture cap("study/06-video/assets/example.mp4");

    if (!cap.isOpened()) {
        std::cerr <<"无法打开视频文件" << endl; 
        return -1;
    }

    
    // 视频的帧率和帧大小
   double fps = cap.get(CAP_PROP_FPS);
   Size frameSize(cap.get(CAP_PROP_FRAME_WIDTH), cap.get(CAP_PROP_FRAME_HEIGHT));

   VideoWriter writer("study/06-video/assets/output.avi",VideoWriter::fourcc('M', 'J', 'P', 'G'),fps, frameSize);

    Mat frame;
    while (true) {
        cap >> frame; // 读取下一帧
        if (frame.empty()) break; 

       // 写入当前帧到文件中 
       writer.write(frame);
       
       imshow("Store Video", frame);

        // 等待30ms，如果有按下esc则可以退出
        if (waitKey(30) == 27) break;
    }

    // 释放VideoCapture对象和关闭窗口
    cap.release();
    destroyAllWindows();

    return 0;
}

// 灰度处理
int Gray()
{
    VideoCapture cap("study/06-video/assets/example.mp4");

    if (!cap.isOpened()) {
        std::cerr <<"无法打开视频文件" << endl; 
        return -1;
    }

    Mat frame;
    while (true) {
        cap >> frame; // 读取下一帧
        if (frame.empty()) break; 

        Mat gray;
        cvtColor(frame, gray, COLOR_BGR2GRAY);
        imshow("Gray Video", gray);

        // 等待30ms，如果有按下esc则可以退出
        if (waitKey(30) == 27) break;
    }

    // 释放VideoCapture对象和关闭窗口
    cap.release();
    destroyAllWindows();

    return 0;
}

// 实时处理视频
int main()
{
    VideoCapture cap("study/06-video/assets/example.mp4");

    if (!cap.isOpened()) {
        std::cerr <<"无法打开视频文件" << endl; 
        return -1;
    }

    Mat prevFrame, nextFrame, diffFrame;
    cap >> prevFrame; 
    cvtColor(prevFrame, prevFrame, COLOR_BGR2GRAY);

    Mat frame;
    while (true) {
        cap >> nextFrame; // 读取下一帧
        if (nextFrame.empty()) break; 

        cvtColor(nextFrame, nextFrame,COLOR_BGR2GRAY);

        //计算帧间差异
        absdiff(prevFrame, nextFrame, diffFrame);

        // 计算帧间差异
        imshow("Motion Detection",  diffFrame);
        prevFrame = nextFrame.clone();

        
        if (waitKey(30) == 27) break;
    }

    // 释放VideoCapture对象和关闭窗口
    cap.release();
    destroyAllWindows();

    return 0;
}