// ============================================================================
// 练习 17：Harris角点检测
// 对应教程：study/04-feature-detection/教程原文.md
// 建议文件名：study/04-feature-detection/code/01_harris.cpp
//
// 本课要练的 OpenCV API
//   cornerHarris、waitKey
//
// 动手步骤
//   1. 按教程原文里的代码块自己敲一遍实现（不要复制粘贴，先写后对照）
//   2. 需要素材时用 study/04-feature-detection/assets/ 下的文件（路径要写全，从仓库根目录算起）
//   3. 运行：.\build.ps1 04_feature_detection_01_harris -Run
//   4. 结果文件统一写回仓库根目录的 output/ 目录
//
// 验收
//   程序能编译运行，且 Harris角点检测 的效果能在窗口里看到
// ============================================================================

#include <opencv2/opencv.hpp>
#include <iostream>

using namespace cv;
using namespace std;

int main()
{
    cv::Mat src = cv::imread("study/04-feature-detection/assets/image.jpg", cv::IMREAD_GRAYSCALE);
    cv::Mat dst, dst_norm;

    // Harris角点检测
    cv::cornerHarris(src, dst, 2, 3, 0.04);

    // 归一化显示
    cv::normalize(dst, dst_norm, 0, 1, cv::NORM_MINMAX, CV_32FC1, cv::Mat());

    cv::Mat result;
    cvtColor(src, result, COLOR_GRAY2BGR);
    // 编译归一化后端响应矩阵 
    for (int y = 0; y < dst_norm.rows; y++) {
        for (int x = 0; x < dst_norm.cols; x++) {
            if (dst_norm.at<float>(y, x) > 0.8) {
                circle(result, Point(x, y), 10, Scalar(0, 0, 255), 2);
            }
        }
    }

    // cv::imshow("Origianl Image", src);
    cv::imshow("Harris Corner", result);
    // cv::imshow("Harris Corners", dst);
    cv::imshow("Harris Response", dst_norm);
    cv::waitKey(0);

    return 0;
}
