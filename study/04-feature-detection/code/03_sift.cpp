// ============================================================================
// 练习 19：SIFT 算法
// 对应教程：study/04-feature-detection/教程原文.md
// 建议文件名：study/04-feature-detection/code/03_sift.cpp
//
// 本课要练的 OpenCV API
//   noArray、drawKeypoints、waitKey
//
// 动手步骤
//   1. 按教程原文里的代码块自己敲一遍实现（不要复制粘贴，先写后对照）
//   2. 需要素材时用 study/04-feature-detection/assets/ 下的文件（路径要写全，从仓库根目录算起）
//   3. 运行：.\build.ps1 04_feature_detection_03_sift -Run
//   4. 结果文件统一写回仓库根目录的 output/ 目录
//
// 验收
//   程序能编译运行，且 SIFT 算法 的效果能在窗口里看到
// ============================================================================

#include <opencv2/opencv.hpp>
#include <opencv2/xfeatures2d.hpp>


int main()
{
    cv::Mat src = cv::imread("study/04-feature-detection/assets/image.jpg", cv::IMREAD_GRAYSCALE); 
    std::vector<cv::KeyPoint> keypoints;
    cv::Mat desriptors;

    // SIFT 特征点检测
    cv::Ptr<cv::SIFT> sift = cv::SIFT::create();
    sift->detectAndCompute(src, cv::noArray(), keypoints, desriptors);

    // 绘制特征点
    cv::Mat output;
    cv::drawKeypoints(src, keypoints, output);
    cv::imshow("SIFT Keypoints", output);
    cv::waitKey(0);

    return 0;
}
