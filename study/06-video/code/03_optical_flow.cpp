// ============================================================================
// 练习 33：光流计算
// 对应教程：study/06-video/教程原文.md
// 建议文件名：study/06-video/code/03_optical_flow.cpp
//
// 本课要练的 OpenCV API
//   cvtColor、goodFeaturesToTrack、calcOpticalFlowPyrLK、waitKey、destroyAllWindows
//
// 动手步骤
//   1. 按教程原文里的代码块自己敲一遍实现（不要复制粘贴，先写后对照）
//   2. 需要素材时用 study/06-video/assets/ 下的文件（路径要写全，从仓库根目录算起）
//   3. 运行：.\build.ps1 06_video_03_optical_flow -Run
//   4. 结果文件统一写回仓库根目录的 output/ 目录
//
// 验收
//   程序能编译运行，且 光流计算 的效果能在窗口里看到
// ============================================================================

#include <opencv2/opencv.hpp>
#include <iostream>

using namespace cv;
using namespace std;

int main()
{
    VideoCapture cap("study/06-video/assets/video.mp4");
    if (!cap.isOpened()) {
        cout << "视频打开错误" << endl; 
        return 0;
    }

    Mat oldFrame, oldGray;
    cap >> oldFrame;
    cvtColor(oldFrame, oldGray, COLOR_BGR2GRAY);
    
    // 选择特征点 
    vector<Point2f> oldPoints; 
    // Shi-Tomasi角点检测
    goodFeaturesToTrack(oldGray, oldPoints, 100, 0.3, 7);

    // 处理视频帧 
    Mat frame, gray;
    while (true) {
        cap >> frame;
        if (frame.empty()) break; 

        cvtColor(frame, gray, COLOR_BGR2GRAY);

        // 计算光流
        /*
            oldGray	    上一帧灰度图像
            gray	    当前帧灰度图像
            oldPoints	上一帧中需要跟踪的特征点坐标
            newPoints	计算得到的特征点新坐标
            status	    每个特征点是否跟踪成功
            err	        每个特征点的跟踪误差
            calcOpticalFlowPyrLK(
                oldGray, gray,
                oldPoints, newPoints,
                status, err,
                Size(21, 21),  // 搜索窗口大小
                3              // 最大金字塔层级
            );
            上面的搜索窗口大小和最大金字塔层数均为默认值
        */
        vector<Point2f> newPoints;
        vector<uchar> status;
        vector<float> err;
        calcOpticalFlowPyrLK(oldGray, gray, oldPoints, newPoints, status, err);

        // 绘制光流轨迹
        for (size_t i = 0; i < oldPoints.size(); i++) {
            if (status[i]) {
                line(frame, oldPoints[i], newPoints[i], Scalar(0, 255, 0), 2);
                circle(frame, newPoints[i], 3, Scalar(0, 0, 255));
            }
        }

        // 更新帧和特征点
        oldGray = gray.clone();
        oldPoints = newPoints;

        imshow("Optical Flow", frame);

        if (waitKey(30) == 27) break;
    }

    cap.release();
    destroyAllWindows();

    return 0;
}
