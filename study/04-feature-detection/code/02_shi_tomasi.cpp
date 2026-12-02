// ============================================================================
// 练习 18：Shi-Tomasi 角点检测
// 对应教程：study/04-feature-detection/教程原文.md
// 建议文件名：study/04-feature-detection/code/02_shi_tomasi.cpp
//
// 本课要练的 OpenCV API
//   goodFeaturesToTrack、waitKey
//
// 动手步骤
//   1. 按教程原文里的代码块自己敲一遍实现（不要复制粘贴，先写后对照）
//   2. 需要素材时用 study/04-feature-detection/assets/ 下的文件（路径要写全，从仓库根目录算起）
//   3. 运行：.\build.ps1 04_feature_detection_02_shi_tomasi -Run
//   4. 结果文件统一写回仓库根目录的 output/ 目录
//
// 验收
//   程序能编译运行，且 Shi-Tomasi 角点检测 的效果能在窗口里看到
// ============================================================================

#include <opencv2/opencv.hpp>
#include <iostream>

using namespace cv;
using namespace std;

int main()
{
    cv::Mat src = cv::imread("study/04-feature-detection/assets/image.jpg");
    cv::Mat grayImage;
    cvtColor(src, grayImage, COLOR_BGR2GRAY);
    std::vector<cv::Point2f> corners;

    //  Shi-Tomasi角点检测
    cv::goodFeaturesToTrack(grayImage, corners, 100, 0.01, 10);

    // 绘制角点
    for (size_t i = 0; i < corners.size(); i++) {
        cv::circle(src, corners[i], 5, cv::Scalar(0, 0, 255), 5);
    }

    cv::imshow("Shi-Tomasi Corners", src);
    cv::waitKey(0);
    
    return 0;
}
