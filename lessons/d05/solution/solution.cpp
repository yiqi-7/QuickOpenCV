// D05 完整教学源码：沿着中间结果找到最早的错误
#include <opencv2/imgproc.hpp>
#include <opencv2/imgcodecs.hpp>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <string>

namespace fs = std::filesystem;

struct Inspection {
    cv::Mat gray;
    cv::Mat response;
    cv::Mat mask;
    int max_area = 0;
    std::string first_difference = "NONE";
};

static cv::Mat makeFixture() {
    cv::Mat image(240, 320, CV_8UC1, cv::Scalar(145));
    cv::line(image, {45, 80}, {260, 145}, cv::Scalar(45), 5);
    cv::circle(image, {190, 185}, 14, cv::Scalar(220), -1);
    return image;
}

static Inspection inspect(const cv::Mat& image) {
    Inspection out;
    out.gray = image.clone();
    cv::Mat closed;
    cv::morphologyEx(out.gray, closed, cv::MORPH_CLOSE,
                     cv::getStructuringElement(cv::MORPH_RECT, {15, 15}));
    cv::subtract(closed, out.gray, out.response);
    cv::threshold(out.response, out.mask, 20, 255, cv::THRESH_BINARY);
    cv::Mat labels, stats, centroids;
    const int count = cv::connectedComponentsWithStats(out.mask, labels, stats, centroids, 8);
    for (int i = 1; i < count; ++i) out.max_area = std::max(out.max_area, stats.at<int>(i, cv::CC_STAT_AREA));
    if (out.mask.empty()) out.first_difference = "MASK_STAGE";
    else if (out.max_area == 0) out.first_difference = "SEGMENT_STAGE";
    else out.first_difference = "NONE";
    return out;
}

int main() {
    const fs::path out_dir = fs::path("runs") / "solutions" / "d05";
    fs::create_directories(out_dir);
    const cv::Mat image = makeFixture();
    const Inspection a = inspect(image);
    const Inspection b = inspect(image);
    cv::Mat overlay;
    cv::cvtColor(image, overlay, cv::COLOR_GRAY2BGR);
    overlay.setTo(cv::Scalar(0, 0, 255), a.mask);
    cv::imwrite((out_dir / "input.png").string(), image);
    cv::imwrite((out_dir / "response.png").string(), a.response);
    cv::imwrite((out_dir / "mask.png").string(), a.mask);
    cv::imwrite((out_dir / "overlay.png").string(), overlay);
    std::ofstream csv(out_dir / "failure_review.csv");
    csv << "run,max_area_px,first_difference,repeat_equal\n";
    const bool repeat_equal = cv::countNonZero(a.mask != b.mask) == 0;
    csv << "baseline," << a.max_area << ',' << a.first_difference << ',' << std::boolalpha
        << repeat_equal << "\n";
    std::ofstream report(out_dir / "failure_review.md");
    report << "# D05 失败追踪\n\n";
    report << "本例固定同一教学输入运行两次，比较中间掩膜和最大连通域。\n\n";
    report << "- max_area_px: " << a.max_area << "\n";
    report << "- first_difference: " << a.first_difference << "\n";
    report << "- 数据来源: TEACHING/FIXTURE\n";
    std::cout << "D05 完整示例运行完成\n"
              << "最大连通域: " << a.max_area << " px\n"
              << "最早差异阶段: " << a.first_difference << "\n"
              << "输出: " << out_dir << "\n";
    return 0;
}
