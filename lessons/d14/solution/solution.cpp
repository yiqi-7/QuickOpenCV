// D14 完整教学源码：RANSAC 单应性与 ROI 合法性
#include <opencv2/calib3d.hpp>
#include <opencv2/imgproc.hpp>
#include <opencv2/imgcodecs.hpp>
#include <filesystem>
#include <fstream>
#include <iostream>

namespace fs = std::filesystem;
int main() {
    const fs::path out = fs::path("runs") / "solutions" / "d14"; fs::create_directories(out);
    std::vector<cv::Point2f> src{{0,0},{100,0},{0,80},{100,80},{35,20},{70,55},{18,60},{82,12}};
    std::vector<cv::Point2f> dst; for (const auto& p : src) dst.push_back({p.x + 12.0f, p.y - 6.0f});
    dst.back() = {300.0f, 300.0f};
    cv::Mat inlier; cv::Mat H = cv::findHomography(src, dst, cv::RANSAC, 3.0, inlier);
    int count = inlier.empty() ? 0 : cv::countNonZero(inlier);
    std::vector<cv::Point2f> roi{{10,10},{90,10},{90,70},{10,70}}, projected;
    if (!H.empty()) cv::perspectiveTransform(roi, projected, H);
    std::ofstream csv(out / "geometry.csv"); csv << "status,inliers,roi_x0,roi_y0,roi_x1,roi_y1,risk\n";
    if (projected.size() == 4) csv << "SUCCESS," << count << ',' << projected[0].x << ',' << projected[0].y << ',' << projected[2].x << ',' << projected[2].y << ",OUTLIER_TEST\n";
    else csv << "REVIEW," << count << ",,,,,EMPTY_H\n";
    cv::Mat canvas(360, 460, CV_8UC3, cv::Scalar(245,245,245));
    for (size_t i=0;i<src.size();++i) { cv::circle(canvas, src[i], 4, i==7?cv::Scalar(0,0,255):cv::Scalar(0,150,0), -1); cv::circle(canvas, {int(dst[i].x+150),int(dst[i].y+120)}, 4, i==7?cv::Scalar(0,0,255):cv::Scalar(255,0,0), -1); }
    cv::imwrite((out / "inliers.png").string(), canvas);
    std::ofstream md(out / "geometry.md"); md << "# D14 RANSAC 单应性\n\n- 输入点对: 8\n- RANSAC 内点: " << count << "\n- 额外离群点: 1\n- 少于 4 对、共线、空 H 应进入 REVIEW。\n";
    std::cout << "D14 完整示例运行完成\nRANSAC 内点: " << count << "/" << src.size() << "\n输出: " << out << "\n";
    return 0;
}
