// D03：比较全局反向阈值与黑帽响应
// 独立 C++17/OpenCV 教学程序。默认读取 data/demo/rgb/g01_002.png，结果写入 runs/solutions/d03。
// 运行示例：solution.exe [input.png] [output_dir]

#include <opencv2/imgcodecs.hpp>
#include <opencv2/imgproc.hpp>

#include <algorithm>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

namespace fs = std::filesystem;

struct KernelSpec {
    int width;
    int height;
    std::string name;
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

void ensureDirectory(const fs::path& directory) {
    std::error_code ec;
    fs::create_directories(directory, ec);
    if (ec) {
        throw std::runtime_error("无法创建输出目录：" + ec.message());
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

cv::Mat syntheticFixture() {
    cv::Mat image(480, 640, CV_8UC1, cv::Scalar(145));
    for (int y = 0; y < image.rows; ++y) {
        const uchar value = static_cast<uchar>(120 + 45.0 * y / std::max(1, image.rows - 1));
        image.row(y).setTo(value);
    }
    cv::line(image, cv::Point(150, 210), cv::Point(490, 300), cv::Scalar(35), 3);
    cv::circle(image, cv::Point(350, 240), 14, cv::Scalar(5), -1);
    return image;
}

cv::Mat loadGray(const fs::path& input) {
    cv::Mat image;
    if (fs::exists(input)) {
        image = cv::imread(input.string(), cv::IMREAD_GRAYSCALE);
    }
    if (image.empty()) {
        std::cerr << "警告：无法读取 " << input << "，使用内置渐变/暗线夹具。\n";
        image = syntheticFixture();
    }
    if (image.empty() || image.type() != CV_8UC1) {
        throw std::runtime_error("输入必须是非空 8 位单通道图像");
    }
    return image;
}

cv::Mat blackhatResponse(const cv::Mat& gray, const cv::Size& kernelSize) {
    if (gray.empty() || gray.type() != CV_8UC1) {
        throw std::invalid_argument("blackhatResponse 需要 CV_8UC1 图像");
    }
    if (kernelSize.width <= 0 || kernelSize.height <= 0 ||
        kernelSize.width % 2 == 0 || kernelSize.height % 2 == 0) {
        throw std::invalid_argument("黑帽核的宽高必须为正奇数");
    }
    const cv::Mat kernel = cv::getStructuringElement(cv::MORPH_RECT, kernelSize);
    cv::Mat closedByHand;
    cv::dilate(gray, closedByHand, kernel);
    cv::erode(closedByHand, closedByHand, kernel);
    cv::Mat responseByHand;
    cv::subtract(closedByHand, gray, responseByHand);

    cv::Mat responseByApi;
    cv::morphologyEx(gray, responseByApi, cv::MORPH_BLACKHAT, kernel);
    double maxDifference = 0.0;
    cv::minMaxLoc(cv::abs(responseByHand - responseByApi), nullptr, &maxDifference);
    if (maxDifference > 1.0) {
        std::cerr << "提示：手写闭运算与 morphologyEx 最大差异=" << maxDifference << '\n';
    }
    return responseByApi;
}

cv::Mat thresholdDark(const cv::Mat& gray, double threshold) {
    cv::Mat mask;
    cv::threshold(gray, mask, threshold, 255.0, cv::THRESH_BINARY_INV);
    return mask;
}

void writeThresholdSweep(const fs::path& output, const cv::Mat& gray,
                         const std::vector<int>& thresholds) {
    std::ofstream csv(output / "global_threshold_sweep.csv", std::ios::trunc);
    if (!csv) {
        throw std::runtime_error("无法创建 global_threshold_sweep.csv");
    }
    csv << "mode,threshold,candidate_pixels,candidate_fraction\n";
    for (int threshold : thresholds) {
        const cv::Mat mask = thresholdDark(gray, threshold);
        csv << "global_binary_inv," << threshold << ',' << cv::countNonZero(mask) << ','
            << std::fixed << std::setprecision(6)
            << static_cast<double>(cv::countNonZero(mask)) / gray.total() << '\n';
    }
}

int main(int argc, char** argv) {
    try {
        const fs::path root = findRepoRoot();
        const fs::path input = argc > 1 ? resolvePath(argv[1], root)
                                        : root / "data" / "demo" / "rgb" / "g01_002.png";
        const fs::path output = argc > 2 ? resolvePath(argv[2], root)
                                         : root / "runs" / "solutions" / "d03";
        ensureDirectory(output);
        const cv::Mat gray = loadGray(input);
        const std::vector<int> globalThresholds = {70, 100, 130};
        writeThresholdSweep(output, gray, globalThresholds);

        const std::vector<KernelSpec> kernels = {
            {5, 5, "5x5"}, {15, 15, "15x15"}, {9, 3, "9x3"}, {3, 9, "3x9"}};
        const std::vector<int> responseThresholds = {10, 20, 30};
        std::ofstream sweep(output / "sweep.csv", std::ios::trunc);
        if (!sweep) {
            throw std::runtime_error("无法创建 sweep.csv");
        }
        sweep << "input,method,kernel,response_threshold,candidate_pixels,candidate_fraction,note\n";
        for (const KernelSpec& spec : kernels) {
            const cv::Mat response = blackhatResponse(gray, cv::Size(spec.width, spec.height));
            const std::string responseName = "response_blackhat_" + spec.name + ".png";
            saveImage(output / responseName, response);
            for (int threshold : responseThresholds) {
                cv::Mat binary;
                cv::threshold(response, binary, threshold, 255.0, cv::THRESH_BINARY);
                const std::string binaryName = "binary_blackhat_" + spec.name + "_gt" +
                                               std::to_string(threshold) + ".png";
                saveImage(output / binaryName, binary);
                const int count = cv::countNonZero(binary);
                sweep << input.filename().string() << ",blackhat," << spec.name << ',' << threshold
                      << ',' << count << ',' << std::fixed << std::setprecision(6)
                      << static_cast<double>(count) / gray.total()
                      << ",普通阈值 response>T（不使用反向阈值）\n";
            }
        }

        const KernelSpec selected = kernels[1];
        const cv::Mat response = blackhatResponse(gray, cv::Size(selected.width, selected.height));
        cv::Mat binary;
        cv::threshold(response, binary, 20, 255.0, cv::THRESH_BINARY);
        saveImage(output / "response.png", response);
        saveImage(output / "binary.png", binary);

        // 亮斑使用顶帽，输出单独命名，避免和黑帽方向混淆。
        const cv::Mat topHatKernel = cv::getStructuringElement(cv::MORPH_RECT, cv::Size(15, 15));
        cv::Mat topHat;
        cv::morphologyEx(gray, topHat, cv::MORPH_TOPHAT, topHatKernel);
        saveImage(output / "response_tophat_15x15.png", topHat);

        cv::Mat toy(1, 5, CV_8UC1);
        toy.at<uchar>(0, 0) = 100;
        toy.at<uchar>(0, 1) = 100;
        toy.at<uchar>(0, 2) = 30;
        toy.at<uchar>(0, 3) = 100;
        toy.at<uchar>(0, 4) = 100;
        const cv::Mat toyKernel = cv::getStructuringElement(cv::MORPH_RECT, cv::Size(3, 1));
        cv::Mat toyClosed;
        cv::morphologyEx(toy, toyClosed, cv::MORPH_CLOSE, toyKernel);
        const int toyResponse = static_cast<int>(toyClosed.at<uchar>(0, 2)) - toy.at<uchar>(0, 2);
        cv::Mat toyAt70;
        cv::threshold(toyClosed - toy, toyAt70, 70, 255, cv::THRESH_BINARY);
        std::cout << "D03：全局反向阈值与黑帽变换\n"
                  << "输入：" << input << "（" << gray.cols << "x" << gray.rows << "）\n"
                  << "已扫描全局阈值 70/100/130、黑帽核 5x5/15x15/9x3/3x9、响应阈值 10/20/30。\n"
                  << "toy [100,100,30,100,100] 的 3x1 闭运算黑帽中心=" << toyResponse
                  << "；严格 response>70 时中心二值=" << static_cast<int>(toyAt70.at<uchar>(0, 2)) << "。\n"
                  << "输出目录：" << output << '\n';
        return 0;
    } catch (const std::exception& ex) {
        std::cerr << "D03 致命错误：" << ex.what() << '\n';
        return 2;
    }
}
