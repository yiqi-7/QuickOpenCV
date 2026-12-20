// D13 完整教学源码：ORB/SIFT 描述子与 KNN 比值测试
#include <opencv2/features2d.hpp>
#include <opencv2/imgproc.hpp>
#include <opencv2/imgcodecs.hpp>
#include <filesystem>
#include <fstream>
#include <iostream>

namespace fs = std::filesystem;
int main() {
    const fs::path out = fs::path("runs") / "solutions" / "d13";
    fs::create_directories(out);
    cv::Mat base(300, 420, CV_8UC1, cv::Scalar(0));
    cv::rectangle(base, {40, 40, 120, 80}, 255, 2);
    cv::circle(base, {250, 150}, 55, 180, 3);
    cv::putText(base, "ORB", {120, 260}, cv::FONT_HERSHEY_SIMPLEX, 1.4, 220, 2);
    cv::Mat shifted;
    cv::warpAffine(base, shifted, cv::getRotationMatrix2D({210, 150}, 3.0, 1.0), base.size());
    auto orb = cv::ORB::create(500);
    std::vector<cv::KeyPoint> k1, k2; cv::Mat d1, d2;
    orb->detectAndCompute(base, cv::noArray(), k1, d1);
    orb->detectAndCompute(shifted, cv::noArray(), k2, d2);
    std::vector<std::vector<cv::DMatch>> knn;
    if (!d1.empty() && !d2.empty()) cv::BFMatcher(cv::NORM_HAMMING).knnMatch(d1, d2, knn, 2);
    std::ofstream csv(out / "matches.csv"); csv << "query_idx,train_idx,d1,d2,keep\n";
    int kept = 0;
    for (const auto& pair : knn) if (pair.size() >= 2) { bool keep = pair[0].distance < 0.75f * pair[1].distance; kept += keep; csv << pair[0].queryIdx << ',' << pair[0].trainIdx << ',' << pair[0].distance << ',' << pair[1].distance << ',' << keep << '\n'; }
    cv::Mat drawn; std::vector<cv::DMatch> good_matches;
    for (const auto& pair : knn) if (pair.size() >= 2 && pair[0].distance < 0.75f * pair[1].distance) good_matches.push_back(pair[0]);
    cv::drawMatches(base, k1, shifted, k2, good_matches, drawn); cv::imwrite((out / "matches.png").string(), drawn);
    std::ofstream report(out / "feature_report.md"); report << "# D13 特征匹配\n\n" << "ORB 关键点: " << k1.size() << " / " << k2.size() << "\n\n" << "KNN 保留: " << kept << "\n\n比值规则 d1 < 0.75*d2；空描述子和近邻不足安全跳过。\n";
    std::cout << "D13 完整示例运行完成\n关键点: " << k1.size() << " / " << k2.size() << "\n保留匹配: " << kept << "\n输出: " << out << "\n";
    return 0;
}
