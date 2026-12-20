// D04：把二值候选像素变成可追溯的组件和判断
// 独立 C++17/OpenCV 教学程序。默认读取 data/demo/mask/g01_002.png，结果写入 runs/solutions/d04。
// 运行示例：solution.exe [mask.png] [output_dir] [area_threshold] [connectivity]

#include <opencv2/imgcodecs.hpp>
#include <opencv2/imgproc.hpp>

#include <algorithm>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace fs = std::filesystem;

struct Config {
    int pixelThreshold = 127;
    int areaThreshold = 500;
    int connectivity = 8;
    cv::Size morphologyKernel{3, 3};
    bool openMask = true;
    cv::Point roiOffset{100, 40};
};

struct Component {
    int label = 0;
    int area = 0;
    cv::Rect localBox{};
    cv::Point2d localCentroid{};
    cv::Rect globalBox{};
    cv::Point2d globalCentroid{};
};

fs::path findRepoRoot() {
    std::error_code ec;
    fs::path current = fs::current_path(ec);
    if (ec) {
        return fs::current_path();
    }
    for (fs::path probe = current; !probe.empty(); probe = probe.parent_path()) {
        if (fs::exists(probe / "data" / "demo")) {
            return probe;
        }
        if (probe == probe.parent_path()) {
            break;
        }
    }
    return current;
}

fs::path resolvePath(const fs::path& path, const fs::path& root) {
    if (path.is_absolute()) {
        return path;
    }
    std::error_code ec;
    if (fs::exists(path, ec)) {
        return fs::absolute(path, ec);
    }
    return root / path;
}

void ensureDirectory(const fs::path& path) {
    std::error_code ec;
    fs::create_directories(path, ec);
    if (ec) {
        throw std::runtime_error("无法创建输出目录：" + path.string() + "：" + ec.message());
    }
}

void saveImage(const fs::path& path, const cv::Mat& image) {
    if (image.empty()) {
        throw std::runtime_error("拒绝保存空图像：" + path.string());
    }
    ensureDirectory(path.parent_path());
    if (!cv::imwrite(path.string(), image)) {
        throw std::runtime_error("写图失败：" + path.string());
    }
}

cv::Mat makeFixture() {
    cv::Mat mask = cv::Mat::zeros(400, 440, CV_8UC1);
    cv::rectangle(mask, cv::Rect(5, 7, 80, 35), cv::Scalar(255), -1);
    cv::line(mask, cv::Point(150, 100), cv::Point(360, 250), cv::Scalar(255), 3);
    cv::circle(mask, cv::Point(300, 100), 12, cv::Scalar(255), -1);
    return mask;
}

cv::Mat loadMask(const fs::path& path) {
    cv::Mat mask;
    if (fs::exists(path)) {
        mask = cv::imread(path.string(), cv::IMREAD_GRAYSCALE);
    }
    if (mask.empty()) {
        std::cerr << "警告：无法读取 " << path << "，使用内置二值夹具。\n";
        mask = makeFixture();
    }
    if (mask.empty()) {
        throw std::runtime_error("输入掩膜为空");
    }
    if (mask.type() != CV_8UC1) {
        throw std::runtime_error("输入掩膜必须是 CV_8UC1");
    }
    return mask;
}

cv::Mat cleanMask(const cv::Mat& input, const Config& config) {
    if (input.empty() || input.type() != CV_8UC1) {
        throw std::invalid_argument("cleanMask 需要非空 CV_8UC1 掩膜");
    }
    if (config.morphologyKernel.width <= 0 || config.morphologyKernel.height <= 0 ||
        config.morphologyKernel.width % 2 == 0 || config.morphologyKernel.height % 2 == 0) {
        throw std::invalid_argument("形态学核宽高必须为正奇数");
    }
    cv::Mat binary;
    cv::threshold(input, binary, config.pixelThreshold, 255.0, cv::THRESH_BINARY);
    if (!config.openMask) {
        return binary;
    }
    const cv::Mat kernel = cv::getStructuringElement(cv::MORPH_RECT, config.morphologyKernel);
    cv::Mat cleaned;
    cv::morphologyEx(binary, cleaned, cv::MORPH_OPEN, kernel);
    return cleaned;
}

std::vector<Component> measureComponents(const cv::Mat& mask, const Config& config) {
    if (mask.empty() || mask.type() != CV_8UC1) {
        throw std::invalid_argument("measureComponents 需要非空 CV_8UC1 掩膜");
    }
    if (config.connectivity != 4 && config.connectivity != 8) {
        throw std::invalid_argument("连通方式只能是 4 或 8");
    }
    cv::Mat labels;
    cv::Mat stats;
    cv::Mat centroids;
    const int count = cv::connectedComponentsWithStats(mask, labels, stats, centroids,
                                                       config.connectivity, CV_32S);
    std::vector<Component> components;
    for (int label = 1; label < count; ++label) {  // 标签 0 是背景，不能参与面积判定。
        Component component;
        component.label = label;
        component.area = stats.at<int>(label, cv::CC_STAT_AREA);
        component.localBox = cv::Rect(stats.at<int>(label, cv::CC_STAT_LEFT),
                                      stats.at<int>(label, cv::CC_STAT_TOP),
                                      stats.at<int>(label, cv::CC_STAT_WIDTH),
                                      stats.at<int>(label, cv::CC_STAT_HEIGHT));
        component.localCentroid = cv::Point2d(centroids.at<double>(label, 0),
                                              centroids.at<double>(label, 1));
        component.globalBox = component.localBox + config.roiOffset;
        component.globalCentroid = component.localCentroid + cv::Point2d(config.roiOffset.x,
                                                                         config.roiOffset.y);
        components.push_back(component);
    }
    std::sort(components.begin(), components.end(),
              [](const Component& left, const Component& right) { return left.area > right.area; });
    return components;
}

std::string decide(const std::string& status, int maxArea, int areaThreshold) {
    if (status != "SUCCESS") {
        return "REVIEW";
    }
    if (areaThreshold <= 0) {
        throw std::invalid_argument("面积阈值必须大于 0");
    }
    return maxArea >= areaThreshold ? "NG" : "OK";
}

void writeComponents(const fs::path& output, const std::vector<Component>& components) {
    std::ofstream csv(output / "components.csv", std::ios::trunc);
    if (!csv) {
        throw std::runtime_error("无法创建 components.csv");
    }
    csv << "label,area_px,local_x,local_y,local_w,local_h,local_cx,local_cy,"
           "global_x,global_y,global_w,global_h,global_cx,global_cy\n";
    csv << std::fixed << std::setprecision(3);
    for (const Component& component : components) {
        csv << component.label << ',' << component.area << ',' << component.localBox.x << ','
            << component.localBox.y << ',' << component.localBox.width << ',' << component.localBox.height
            << ',' << component.localCentroid.x << ',' << component.localCentroid.y << ','
            << component.globalBox.x << ',' << component.globalBox.y << ',' << component.globalBox.width
            << ',' << component.globalBox.height << ',' << component.globalCentroid.x << ','
            << component.globalCentroid.y << '\n';
    }
}

cv::Mat makeOverlay(const cv::Mat& mask, const std::vector<Component>& components,
                    const Config& config) {
    cv::Mat overlay;
    cv::cvtColor(mask, overlay, cv::COLOR_GRAY2BGR);
    for (const Component& component : components) {
        const cv::Rect box = component.globalBox;
        cv::rectangle(overlay, component.localBox, cv::Scalar(0, 0, 255), 2);
        cv::circle(overlay,
                   cv::Point(static_cast<int>(std::lround(component.localCentroid.x)),
                             static_cast<int>(std::lround(component.localCentroid.y))),
                   3, cv::Scalar(0, 255, 0), -1);
        cv::putText(overlay, "A=" + std::to_string(component.area),
                    component.localBox.tl() + cv::Point(2, -3), cv::FONT_HERSHEY_SIMPLEX,
                    0.45, cv::Scalar(255, 0, 0), 1, cv::LINE_AA);
        (void)box;  // global box 已在 CSV 记录；overlay 保持 ROI 局部图坐标可读。
    }
    cv::putText(overlay, "ROI offset=(" + std::to_string(config.roiOffset.x) + "," +
                std::to_string(config.roiOffset.y) + ")", cv::Point(8, 20),
                cv::FONT_HERSHEY_SIMPLEX, 0.5, cv::Scalar(255, 255, 0), 1, cv::LINE_AA);
    return overlay;
}

void writePrediction(const fs::path& output, const Config& config, const std::string& status,
                     const std::string& prediction, int maxArea, std::size_t componentCount) {
    std::ofstream csv(output / "predictions.csv", std::ios::trunc);
    if (!csv) {
        throw std::runtime_error("无法创建 predictions.csv");
    }
    csv << "sample_id,status,prediction,max_area_px,area_threshold_px,components,"
           "connectivity,pixel_threshold,kernel_w,kernel_h,roi_offset_x,roi_offset_y\n";
    csv << "demo_mask," << status << ',' << prediction << ',' << maxArea << ','
        << config.areaThreshold << ',' << componentCount << ',' << config.connectivity << ','
        << config.pixelThreshold << ',' << config.morphologyKernel.width << ','
        << config.morphologyKernel.height << ',' << config.roiOffset.x << ',' << config.roiOffset.y
        << '\n';
}

void printConnectivityToy() {
    cv::Mat toy = cv::Mat::zeros(3, 3, CV_8UC1);
    toy.at<uchar>(0, 0) = 255;
    toy.at<uchar>(1, 1) = 255;
    cv::Mat labels4;
    cv::Mat labels8;
    const int count4 = cv::connectedComponents(toy, labels4, 4) - 1;
    const int count8 = cv::connectedComponents(toy, labels8, 8) - 1;
    std::cout << "角接触教学夹具：4 连通前景=" << count4 << " 块，8 连通前景=" << count8 << " 块。\n";
}

int main(int argc, char** argv) {
    try {
        const fs::path root = findRepoRoot();
        const fs::path input = argc > 1 ? resolvePath(argv[1], root)
                                        : root / "data" / "demo" / "mask" / "g01_002.png";
        const fs::path output = argc > 2 ? resolvePath(argv[2], root)
                                         : root / "runs" / "solutions" / "d04";
        Config config;
        if (argc > 3) {
            config.areaThreshold = std::stoi(argv[3]);
        }
        if (argc > 4) {
            config.connectivity = std::stoi(argv[4]);
        }
        if (config.areaThreshold <= 0) {
            throw std::invalid_argument("面积阈值必须大于 0");
        }
        if (config.connectivity != 4 && config.connectivity != 8) {
            throw std::invalid_argument("连通方式必须为 4 或 8");
        }
        ensureDirectory(output);
        const cv::Mat inputMask = loadMask(input);
        const cv::Mat cleaned = cleanMask(inputMask, config);
        const std::vector<Component> components = measureComponents(cleaned, config);
        int maxArea = 0;
        for (const Component& component : components) {
            maxArea = std::max(maxArea, component.area);
        }
        const std::string status = "SUCCESS";
        const std::string prediction = decide(status, maxArea, config.areaThreshold);
        writeComponents(output, components);
        saveImage(output / "input_mask.png", inputMask);
        saveImage(output / "cleaned_mask.png", cleaned);
        saveImage(output / "overlay.png", makeOverlay(cleaned, components, config));
        writePrediction(output, config, status, prediction, maxArea, components.size());
        printConnectivityToy();
        std::cout << "D04：连通域、ROI 偏移和面积判定\n"
                  << "输入：" << input << "，局部掩膜尺寸=" << cleaned.cols << "x" << cleaned.rows << '\n'
                  << "组件数=" << components.size() << "，max_area_px=" << maxArea
                  << "，阈值=" << config.areaThreshold << "，预测=" << prediction << '\n'
                  << "CSV 中的框和质心已加回 ROI 偏移 (" << config.roiOffset.x << ','
                  << config.roiOffset.y << ")；背景标签 0 未参与统计。\n"
                  << "输出目录：" << output << '\n';
        return 0;
    } catch (const std::exception& ex) {
        std::cerr << "D04 致命错误：" << ex.what() << '\n';
        return 2;
    }
}
