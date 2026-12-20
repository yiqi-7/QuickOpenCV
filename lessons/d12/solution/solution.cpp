// D12 完整教学示例：固定 ROI、边界定位与模板匹配三条基线。
// 独立运行：C++17 + OpenCV 4；默认把 CSV 和图像写入 runs/solutions/d12/。
// 程序创建可复现的合成轨面，不读取参考答案或外部图片。
#include <opencv2/core.hpp>
#include <opencv2/imgcodecs.hpp>
#include <opencv2/imgproc.hpp>

#include <algorithm>
#include <chrono>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <random>
#include <sstream>
#include <string>
#include <vector>

namespace fs = std::filesystem;
using Clock = std::chrono::steady_clock;

struct LocateResult {
    bool ok = false;
    cv::Rect roi;
    double score = 0.0;
    std::string status = "ROI_FAIL";
    std::string reason;
};

struct Row {
    std::string method;
    LocateResult result;
    double iou = 0.0;
    double milliseconds = 0.0;
};

cv::Mat makeReferenceScene() {
    cv::Mat image(240, 320, CV_8UC3);
    for (int y = 0; y < image.rows; ++y) {
        for (int x = 0; x < image.cols; ++x) {
            const auto value = static_cast<unsigned char>(70 + (x * 3 + y * 2) % 60);
            image.at<cv::Vec3b>(y, x) = cv::Vec3b(value, value, value);
        }
    }
    // Two vertical rail-bed boundaries. Short cross-ties are distractors for edge detection.
    cv::line(image, {30, 35}, {30, 210}, {230, 230, 230}, 3, cv::LINE_AA);
    cv::line(image, {130, 35}, {130, 210}, {230, 230, 230}, 3, cv::LINE_AA);
    for (int y = 55; y < 205; y += 22) {
        cv::line(image, {20, y}, {142, y + 2}, {150, 150, 150}, 1, cv::LINE_AA);
    }
    // A deterministic, high-variance patch provides an identifiable template.
    std::mt19937 rng(12012);
    std::uniform_int_distribution<int> noise(0, 255);
    cv::Mat patch(18, 24, CV_8UC1);
    for (int y = 0; y < patch.rows; ++y) {
        for (int x = 0; x < patch.cols; ++x) {
            patch.at<unsigned char>(y, x) = static_cast<unsigned char>(noise(rng));
        }
    }
    cv::Mat patchBgr;
    cv::cvtColor(patch, patchBgr, cv::COLOR_GRAY2BGR);
    patchBgr.copyTo(image(cv::Rect(60, 45, patch.cols, patch.rows)));
    cv::rectangle(image, {60, 45, patch.cols, patch.rows}, {0, 180, 255}, 1);
    cv::putText(image, "synthetic rail scene", {8, 22}, cv::FONT_HERSHEY_SIMPLEX, 0.48,
                {255, 255, 255}, 1, cv::LINE_AA);
    return image;
}

cv::Mat shiftImage(const cv::Mat& source, double dx, double dy) {
    const cv::Matx23d matrix(1.0, 0.0, dx, 0.0, 1.0, dy);
    cv::Mat target;
    cv::warpAffine(source, target, matrix, source.size(), cv::INTER_LINEAR,
                   cv::BORDER_CONSTANT, cv::Scalar(20, 20, 20));
    return target;
}

cv::Rect clipRect(const cv::Rect& rect, const cv::Size& size) {
    return rect & cv::Rect(0, 0, size.width, size.height);
}

double rectIoU(const cv::Rect& a, const cv::Rect& b) {
    const cv::Rect intersection = a & b;
    const double interArea = static_cast<double>(intersection.area());
    const double unionArea = static_cast<double>(a.area() + b.area()) - interArea;
    return unionArea <= 0.0 ? 1.0 : interArea / unionArea;
}

LocateResult locateEdges(const cv::Mat& image, int y0 = 38, int y1 = 208) {
    LocateResult answer;
    if (image.empty() || image.type() != CV_8UC3) {
        answer.reason = "输入图像为空或类型不是 CV_8UC3";
        return answer;
    }
    cv::Mat gray, edges;
    cv::cvtColor(image, gray, cv::COLOR_BGR2GRAY);
    cv::Canny(gray, edges, 50, 150);
    y0 = std::clamp(y0, 0, image.rows - 1);
    y1 = std::clamp(y1, y0 + 1, image.rows);
    std::vector<int> columnEnergy(static_cast<std::size_t>(image.cols), 0);
    for (int x = 0; x < image.cols; ++x) {
        columnEnergy[static_cast<std::size_t>(x)] = cv::countNonZero(edges(cv::Rect(x, y0, 1, y1 - y0)));
    }

    auto peakIn = [&columnEnergy](int first, int last) {
        int peakX = -1;
        int peakValue = -1;
        for (int x = std::max(first, 0); x < std::min(last, static_cast<int>(columnEnergy.size())); ++x) {
            if (columnEnergy[static_cast<std::size_t>(x)] > peakValue) {
                peakX = x;
                peakValue = columnEnergy[static_cast<std::size_t>(x)];
            }
        }
        return std::pair<int, int>{peakX, peakValue};
    };
    const auto left = peakIn(12, image.cols / 2 - 10);
    const auto right = peakIn(image.cols / 2 + 10, image.cols - 12);
    if (left.first < 0 || right.first < 0 || left.second < (y1 - y0) / 2 || right.second < (y1 - y0) / 2) {
        answer.reason = "左右边界证据不足：ROI_FAIL，不退化为整幅图";
        return answer;
    }
    const int width = right.first - left.first;
    if (width <= 0 || width < image.cols / 5 || width > image.cols * 3 / 4) {
        answer.reason = "边界顺序错误或宽度超出合理范围";
        return answer;
    }
    answer.roi = clipRect(cv::Rect(left.first, 58, width + 1, 125), image.size());
    if (answer.roi.empty()) {
        answer.reason = "裁剪后的边界 ROI 为空";
        return answer;
    }
    answer.ok = true;
    answer.status = "OK";
    answer.score = std::min(left.second, right.second) / static_cast<double>(y1 - y0);
    answer.reason = "Canny 列能量定位左右边界；已检查顺序、间距与图像边界";
    return answer;
}

LocateResult locateTemplate(const cv::Mat& searchImage, const cv::Mat& templateImage,
                            const cv::Rect& referenceRoi, const cv::Point& templateOrigin,
                            cv::Mat* normalizedScore = nullptr) {
    LocateResult answer;
    if (searchImage.empty() || templateImage.empty()) {
        answer.reason = "搜索图或模板为空";
        return answer;
    }
    if (templateImage.cols > searchImage.cols || templateImage.rows > searchImage.rows) {
        answer.reason = "模板大于搜索图，拒绝匹配";
        return answer;
    }
    cv::Mat templGray;
    if (templateImage.channels() == 1) templGray = templateImage;
    else cv::cvtColor(templateImage, templGray, cv::COLOR_BGR2GRAY);
    cv::Scalar mean, stddev;
    cv::meanStdDev(templGray, mean, stddev);
    if (stddev[0] < 2.0) {
        answer.reason = "模板近似常量，归一化相关性不可靠";
        return answer;
    }
    cv::Mat searchGray;
    if (searchImage.channels() == 1) searchGray = searchImage;
    else cv::cvtColor(searchImage, searchGray, cv::COLOR_BGR2GRAY);
    cv::Mat scores;
    cv::matchTemplate(searchGray, templGray, scores, cv::TM_CCOEFF_NORMED);
    double minScore = 0.0, maxScore = 0.0;
    cv::Point minPoint, maxPoint;
    cv::minMaxLoc(scores, &minScore, &maxScore, &minPoint, &maxPoint);
    if (normalizedScore != nullptr) *normalizedScore = scores.clone();
    if (!std::isfinite(maxScore) || maxScore < 0.25) {
        answer.reason = "最高相关性低于教学阈值 0.25";
        return answer;
    }

    // Suppress the best peak neighbourhood and inspect the runner-up for ambiguity.
    cv::Mat suppressed = scores.clone();
    const cv::Rect peakArea(std::max(0, maxPoint.x - templGray.cols / 2),
                            std::max(0, maxPoint.y - templGray.rows / 2),
                            std::min(scores.cols - std::max(0, maxPoint.x - templGray.cols / 2), templGray.cols),
                            std::min(scores.rows - std::max(0, maxPoint.y - templGray.rows / 2), templGray.rows));
    if (!peakArea.empty()) suppressed(peakArea).setTo(-1.0f);
    double runnerUp = -1.0;
    cv::minMaxLoc(suppressed, nullptr, &runnerUp, nullptr, nullptr);

    // The peak is a template-window top-left, not the workpiece origin.
    const cv::Point displacement = maxPoint - templateOrigin;
    answer.roi = clipRect(cv::Rect(referenceRoi.x + displacement.x,
                                   referenceRoi.y + displacement.y,
                                   referenceRoi.width, referenceRoi.height), searchImage.size());
    if (answer.roi.empty()) {
        answer.reason = "匹配到的 ROI 完全越界";
        return answer;
    }
    answer.ok = true;
    answer.status = "OK";
    answer.score = maxScore;
    std::ostringstream detail;
    detail << "峰值左上角=(" << maxPoint.x << ',' << maxPoint.y << ")，次峰=" << std::fixed
           << std::setprecision(3) << runnerUp << "；位移=峰坐标-模板参考原点";
    if (runnerUp >= 0.0 && maxScore - runnerUp < 0.03) detail << "；提示：存在竞争峰";
    answer.reason = detail.str();
    return answer;
}

void writeRow(std::ofstream& csv, const Row& row) {
    csv << row.method << ',' << row.result.status << ',' << row.result.roi.x << ',' << row.result.roi.y
        << ',' << row.result.roi.width << ',' << row.result.roi.height << ',' << std::fixed
        << std::setprecision(4) << row.result.score << ',' << row.iou << ',' << row.milliseconds << ",\""
        << row.result.reason << "\"\n";
}

int main(int argc, char** argv) {
    try {
        const fs::path outDir = argc > 1 ? fs::path(argv[1]) : fs::path("runs/solutions/d12");
        fs::create_directories(outDir);
        const cv::Mat reference = makeReferenceScene();
        constexpr double dx = 12.0, dy = -6.0;
        const cv::Mat target = shiftImage(reference, dx, dy);
        const cv::Rect referenceRoi(30, 20, 100, 80);
        const cv::Rect truthTargetRoi(42, 14, 100, 80);
        const cv::Rect edgeTruth(42, 52, 100, 125);

        std::vector<Row> rows;
        const auto fixedStart = Clock::now();
        LocateResult fixed;
        fixed.roi = clipRect(referenceRoi, target.size());
        fixed.ok = !fixed.roi.empty();
        fixed.status = fixed.ok ? "OK" : "ROI_FAIL";
        fixed.score = 1.0;
        fixed.reason = "最简单基线：假设相机与工件位置不变";
        const double fixedMs = std::chrono::duration<double, std::milli>(Clock::now() - fixedStart).count();
        rows.push_back({"fixed_roi", fixed, rectIoU(fixed.roi, truthTargetRoi), fixedMs});

        const auto edgeStart = Clock::now();
        LocateResult edges = locateEdges(target);
        const double edgeMs = std::chrono::duration<double, std::milli>(Clock::now() - edgeStart).count();
        rows.push_back({"canny_edges", edges, edges.ok ? rectIoU(edges.roi, edgeTruth) : 0.0, edgeMs});
        cv::Mat edgeFit = target.clone();
        if (edges.ok) {
            cv::rectangle(edgeFit, edges.roi, {0, 255, 0}, 2);
            cv::putText(edgeFit, "Canny boundary ROI", {8, 230}, cv::FONT_HERSHEY_SIMPLEX, 0.5,
                        {0, 255, 0}, 1, cv::LINE_AA);
        } else {
            cv::putText(edgeFit, "ROI_FAIL: " + edges.reason, {8, 230}, cv::FONT_HERSHEY_SIMPLEX, 0.4,
                        {0, 0, 255}, 1, cv::LINE_AA);
        }
        cv::imwrite((outDir / "edge_fit.png").string(), edgeFit);

        const cv::Rect templateRect(60, 45, 24, 18);
        const cv::Mat templ = reference(templateRect).clone();
        cv::Mat scoreMap;
        const auto templateStart = Clock::now();
        LocateResult templResult = locateTemplate(target, templ, referenceRoi, templateRect.tl(), &scoreMap);
        const double templateMs = std::chrono::duration<double, std::milli>(Clock::now() - templateStart).count();
        rows.push_back({"template_match", templResult,
                        templResult.ok ? rectIoU(templResult.roi, truthTargetRoi) : 0.0, templateMs});
        if (!scoreMap.empty()) {
            cv::Mat normalized8u, colored;
            scoreMap.convertTo(normalized8u, CV_8U, 127.5, 127.5);
            cv::applyColorMap(normalized8u, colored, cv::COLORMAP_TURBO);
            cv::imwrite((outDir / "score_map.png").string(), colored);
            cv::FileStorage storage((outDir / "score_map.yml").string(), cv::FileStorage::WRITE);
            storage << "response" << scoreMap;
            storage.release();
        }

        // Exercise two failure states explicitly; they remain ROI_FAIL rather than silently succeeding.
        const cv::Mat constantTemplate(20, 20, CV_8UC1, cv::Scalar(90));
        const LocateResult constantCheck = locateTemplate(target, constantTemplate, referenceRoi, {0, 0});
        const cv::Mat oversizedTemplate(target.rows + 1, target.cols + 1, CV_8UC1, cv::Scalar(20));
        const LocateResult oversizedCheck = locateTemplate(target, oversizedTemplate, referenceRoi, {0, 0});

        std::ofstream csv(outDir / "roi_baselines.csv", std::ios::binary);
        csv << "method,status,x,y,width,height,peak_score,rect_iou_vs_fixture,elapsed_ms,reason\n";
        for (const auto& row : rows) writeRow(csv, row);
        csv << "constant_template," << (constantCheck.ok ? "OK" : "ROI_FAIL") << ",0,0,0,0,0,0,0,\""
            << constantCheck.reason << "\"\n";
        csv << "oversized_template," << (oversizedCheck.ok ? "OK" : "ROI_FAIL") << ",0,0,0,0,0,0,0,\""
            << oversizedCheck.reason << "\"\n";
        csv.close();

        std::cout << "D12 固定 ROI / Canny 边界 / 模板匹配教学示例（合成数据）\n"
                  << "输出目录：" << outDir.string() << "\n"
                  << "已知模板原点 (60,45) -> (72,39)，ROI 左上 (30,20) -> (42,14)。\n";
        for (const auto& row : rows) {
            std::cout << "  " << row.method << "：" << row.result.status << "，ROI=("
                      << row.result.roi.x << ',' << row.result.roi.y << ',' << row.result.roi.width << ','
                      << row.result.roi.height << ")，IoU=" << std::fixed << std::setprecision(3) << row.iou
                      << "，耗时=" << row.milliseconds << " ms\n";
        }
        std::cout << "  常量模板：" << (constantCheck.ok ? "意外通过" : "明确拒绝")
                  << "；过大模板：" << (oversizedCheck.ok ? "意外通过" : "明确拒绝") << "。\n"
                  << "结果：roi_baselines.csv、edge_fit.png、score_map.png、score_map.yml\n";
        return 0;
    } catch (const cv::Exception& error) {
        std::cerr << "OpenCV 错误：" << error.what() << '\n';
        return 2;
    } catch (const std::exception& error) {
        std::cerr << "运行错误：" << error.what() << '\n';
        return 2;
    }
}
