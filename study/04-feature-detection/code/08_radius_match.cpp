// ============================================================================
// 练习 24：基于距离的筛选
// 对应教程：study/04-feature-detection/教程原文.md
// 建议文件名：study/04-feature-detection/code/08_radius_match.cpp
//
// 本课要练的 OpenCV API
//   noArray、radiusMatch、drawMatches、waitKey
//
// 动手步骤
//   1. 按教程原文里的代码块自己敲一遍实现（不要复制粘贴，先写后对照）
//   2. 需要素材时用 study/04-feature-detection/assets/ 下的文件（路径要写全，从仓库根目录算起）
//   3. 运行：.\build.ps1 04_feature_detection_08_radius_match -Run
//   4. 结果文件统一写回仓库根目录的 output/ 目录
//
// 验收
//   程序能编译运行，且 基于距离的筛选 的效果能在窗口里看到
// ============================================================================

#include <opencv2/opencv.hpp>
#include <opencv2/xfeatures2d.hpp>

int main()
{
    cv::Mat src1 = cv::imread("study/04-feature-detection/assets/image1.jpg");
    cv::Mat src2 = cv::imread("study/04-feature-detection/assets/image2.jpg");
    std::vector<cv::KeyPoint> keypoints1, keypoints2;
    cv::Mat descriptors1, descriptors2;

    // SIFT特征点检测
    cv::Ptr<cv::SIFT> sift = cv::SIFT::create();
    sift->detectAndCompute(src1, cv::noArray(), keypoints1, descriptors1);
    sift->detectAndCompute(src2, cv::noArray(), keypoints2, descriptors2);

    // BFMatcher 匹配 
    cv::BFMatcher matcher(cv::NORM_L2);
    std::vector<std::vector<cv::DMatch>> mathces;
    // 基于距离的筛选
    matcher.radiusMatch(descriptors1, descriptors2, mathces, 50);

    // 绘制匹配结果
    cv::Mat output;
    cv::drawMatches(src1, keypoints1, src2, keypoints2, mathces, output);

    cv::imshow("Filtered Matches", output);
    cv::waitKey(0);

    return 0;
}
