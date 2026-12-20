// D02：看清光照、噪声和滤波分别改变了什么
// 独立 C++17/OpenCV 教学程序。默认读取 data/demo/rgb/g01_002.png，结果写入 runs/solutions/d02。
// 运行示例：solution.exe [input.png] [output_dir]

#include <opencv2/imgcodecs.hpp>
#include <opencv2/imgproc.hpp>

#include <algorithm>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <map>
#include <random>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

namespace fs = std::filesystem;

struct GraySummary {
    double mean = 0.0;
    double stddev = 0.0;
    double zeroFraction = 0.0;
    double fullFraction = 0.0;
    std::vector<int> histogram;
};

struct NamedImage {
    std::string name;
    cv::Mat image;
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
        throw std::runtime_error("无法创建输出目录 " + directory.string() + "：" + ec.message());
    }
}

void saveImage(const fs::path& path, const cv::Mat& image) {
    if (image.empty()) {
        throw std::runtime_error("拒绝保存空图像：" + path.string());
    }
    ensureDirectory(path.parent_path());
    try {
        if (!cv::imwrite(path.string(), image)) {
            throw std::runtime_error("imwrite 返回失败：" + path.string());
        }
    } catch (const cv::Exception& ex) {
        throw std::runtime_error("保存图像异常 " + path.string() + "：" + ex.what());
    }
}

cv::Mat makeSyntheticFixture() {
    cv::Mat image(480, 640, CV_8UC3, cv::Scalar(145, 145, 145));
    for (int y = 0; y < image.rows; ++y) {
        const int brightness = static_cast<int>(20.0 * y / std::max(1, image.rows - 1));
        image.row(y) += cv::Scalar(brightness, brightness, brightness);
    }
    cv::line(image, cv::Point(150, 210), cv::Point(490, 300), cv::Scalar(35, 35, 35), 3);
    cv::rectangle(image, cv::Rect(100, 40, 440, 400), cv::Scalar(220, 220, 220), 2);
    return image;
}

cv::Mat loadOrCreate(const fs::path& input) {
    cv::Mat image;
    if (fs::exists(input)) {
        try {
            image = cv::imread(input.string(), cv::IMREAD_COLOR);
        } catch (const cv::Exception& ex) {
            throw std::runtime_error("读取输入异常：" + std::string(ex.what()));
        }
    }
    if (image.empty()) {
        std::cerr << "警告：无法读取 " << input << "，改用内置独立教学夹具。\n";
        image = makeSyntheticFixture();
    }
    if (image.empty() || image.channels() != 3) {
        throw std::runtime_error("输入必须是非空三通道彩色图像");
    }
    return image;
}

cv::Mat toGray(const cv::Mat& image) {
    cv::Mat gray;
    if (image.channels() == 1) {
        gray = image.clone();
    } else {
        cv::cvtColor(image, gray, cv::COLOR_BGR2GRAY);
    }
    if (gray.type() != CV_8UC1) {
        throw std::runtime_error("灰度图必须是 CV_8UC1");
    }
    return gray;
}

cv::Mat scaleBrightness(const cv::Mat& gray, double factor) {
    cv::Mat floatImage;
    gray.convertTo(floatImage, CV_32F);
    floatImage *= factor;
    cv::Mat result;
    floatImage.convertTo(result, CV_8U);  // convertTo 会饱和到 [0,255]
    return result;
}

cv::Mat addSaltPepper(const cv::Mat& gray, int seed, double probability) {
    cv::Mat result = gray.clone();
    std::mt19937 generator(static_cast<unsigned int>(seed));
    std::uniform_real_distribution<double> uniform(0.0, 1.0);
    std::uniform_int_distribution<int> value(0, 1);
    for (int y = 0; y < result.rows; ++y) {
        auto* row = result.ptr<uchar>(y);
        for (int x = 0; x < result.cols; ++x) {
            if (uniform(generator) < probability) {
                row[x] = value(generator) == 0 ? 0 : 255;
            }
        }
    }
    return result;
}

GraySummary summarizeGray(const cv::Mat& gray) {
    if (gray.empty() || gray.type() != CV_8UC1) {
        throw std::invalid_argument("summarizeGray 需要非空 CV_8UC1 图像");
    }
    cv::Scalar mean;
    cv::Scalar stddev;
    cv::meanStdDev(gray, mean, stddev);
    const double pixels = static_cast<double>(gray.total());
    GraySummary result;
    result.mean = mean[0];
    result.stddev = stddev[0];
    result.zeroFraction = static_cast<double>(cv::countNonZero(gray == 0)) / pixels;
    result.fullFraction = static_cast<double>(cv::countNonZero(gray == 255)) / pixels;
    result.histogram.assign(256, 0);
    for (int y = 0; y < gray.rows; ++y) {
        const auto* row = gray.ptr<uchar>(y);
        for (int x = 0; x < gray.cols; ++x) {
            ++result.histogram[row[x]];
        }
    }
    return result;
}

cv::Rect clipRect(const cv::Rect& rectangle, const cv::Size& size) {
    return rectangle & cv::Rect(0, 0, size.width, size.height);
}

double windowMean(const cv::Mat& gray, cv::Rect rectangle) {
    rectangle = clipRect(rectangle, gray.size());
    if (rectangle.width <= 0 || rectangle.height <= 0) {
        return std::numeric_limits<double>::quiet_NaN();
    }
    return cv::mean(gray(rectangle))[0];
}

cv::Mat makeGrid(const std::vector<NamedImage>& images) {
    constexpr int tileWidth = 320;
    constexpr int tileHeight = 250;
    const int columns = 2;
    const int rows = static_cast<int>((images.size() + columns - 1) / columns);
    cv::Mat grid(rows * tileHeight, columns * tileWidth, CV_8UC3, cv::Scalar(32, 32, 32));
    for (std::size_t i = 0; i < images.size(); ++i) {
        cv::Mat gray = images[i].image;
        cv::Mat color;
        if (gray.channels() == 1) {
            cv::cvtColor(gray, color, cv::COLOR_GRAY2BGR);
        } else {
            color = gray;
        }
        cv::Mat tile;
        const double scale = std::min((tileWidth - 16.0) / color.cols,
                                      (tileHeight - 42.0) / color.rows);
        cv::resize(color, tile, cv::Size(), scale, scale, cv::INTER_AREA);
        const int row = static_cast<int>(i) / columns;
        const int column = static_cast<int>(i) % columns;
        const cv::Rect area(column * tileWidth + 8, row * tileHeight + 34,
                            tileWidth - 16, tileHeight - 42);
        const cv::Point position(area.x + (area.width - tile.cols) / 2,
                                 area.y + (area.height - tile.rows) / 2);
        tile.copyTo(grid(cv::Rect(position.x, position.y, tile.cols, tile.rows)));
        cv::putText(grid, images[i].name, cv::Point(column * tileWidth + 10, row * tileHeight + 23),
                    cv::FONT_HERSHEY_SIMPLEX, 0.52, cv::Scalar(240, 240, 240), 1, cv::LINE_AA);
    }
    return grid;
}

void writeStats(const fs::path& output, const std::vector<NamedImage>& images,
                const cv::Rect& scratchWindow, const cv::Rect& backgroundWindow) {
    std::ofstream csv(output / "stats.csv", std::ios::trunc);
    if (!csv) {
        throw std::runtime_error("无法创建 stats.csv");
    }
    csv << "name,mean,stddev,zero_fraction,full_fraction,scratch_mean,background_mean,dark_contrast,";
    csv << "scratch_x,scratch_y,scratch_w,scratch_h,background_x,background_y,background_w,background_h\n";
    csv << std::fixed << std::setprecision(6);
    for (const NamedImage& named : images) {
        const GraySummary summary = summarizeGray(named.image);
        const double scratch = windowMean(named.image, scratchWindow);
        const double background = windowMean(named.image, backgroundWindow);
        csv << named.name << ',' << summary.mean << ',' << summary.stddev << ','
            << summary.zeroFraction << ',' << summary.fullFraction << ','
            << scratch << ',' << background << ',' << (background - scratch) << ','
            << scratchWindow.x << ',' << scratchWindow.y << ',' << scratchWindow.width << ','
            << scratchWindow.height << ',' << backgroundWindow.x << ',' << backgroundWindow.y << ','
            << backgroundWindow.width << ',' << backgroundWindow.height << '\n';
        std::cout << "  " << std::setw(13) << named.name << " 均值=" << std::setprecision(2)
                  << summary.mean << " 标准差=" << summary.stddev << " 0占比="
                  << summary.zeroFraction * 100.0 << "% 255占比=" << summary.fullFraction * 100.0
                  << "% 暗划痕对比度=" << background - scratch << '\n';
    }
}

void writeProfiles(const fs::path& output, const std::vector<NamedImage>& images,
                   int y, const cv::Rect& scratchWindow, const cv::Rect& backgroundWindow) {
    std::ofstream csv(output / "profiles.csv", std::ios::trunc);
    if (!csv) {
        throw std::runtime_error("无法创建 profiles.csv");
    }
    csv << "x,y,scratch_window,background_window";
    for (const NamedImage& named : images) {
        csv << ',' << named.name;
    }
    csv << '\n';
    const int row = std::clamp(y, 0, images.front().image.rows - 1);
    for (int x = 0; x < images.front().image.cols; ++x) {
        const bool inScratch = scratchWindow.contains(cv::Point(x, row));
        const bool inBackground = backgroundWindow.contains(cv::Point(x, row));
        csv << x << ',' << row << ',' << (inScratch ? 1 : 0) << ',' << (inBackground ? 1 : 0);
        for (const NamedImage& named : images) {
            csv << ',' << static_cast<int>(named.image.at<uchar>(row, x));
        }
        csv << '\n';
    }
}

int main(int argc, char** argv) {
    try {
        const fs::path root = findRepoRoot();
        const fs::path input = argc > 1 ? resolvePath(argv[1], root)
                                        : root / "data" / "demo" / "rgb" / "g01_002.png";
        const fs::path output = argc > 2 ? resolvePath(argv[2], root)
                                         : root / "runs" / "solutions" / "d02";
        ensureDirectory(output);
        const cv::Mat color = loadOrCreate(input);
        const cv::Mat gray = toGray(color);
        const cv::Mat dark = scaleBrightness(gray, 0.6);
        const cv::Mat bright = scaleBrightness(gray, 1.5);
        cv::Mat blurred;
        cv::GaussianBlur(gray, blurred, cv::Size(3, 3), 0.8);
        const cv::Mat saltPepper = addSaltPepper(gray, 314, 0.008);
        cv::Mat median3;
        cv::Mat median5;
        cv::Mat gaussian3;
        cv::medianBlur(saltPepper, median3, 3);
        cv::medianBlur(saltPepper, median5, 5);
        cv::GaussianBlur(saltPepper, gaussian3, cv::Size(3, 3), 0.8);

        std::vector<NamedImage> images = {
            {"original", gray}, {"brightness_0.6", dark}, {"brightness_1.5", bright},
            {"gaussian_from_original", blurred}, {"salt_pepper", saltPepper},
            {"median_3x3", median3}, {"median_5x5", median5}, {"gaussian_3x3", gaussian3}};
        const cv::Rect scratchWindow = clipRect(cv::Rect(gray.cols / 2 - 20, gray.rows / 2 - 20, 40, 40), gray.size());
        const cv::Rect backgroundWindow = clipRect(cv::Rect(gray.cols / 2 - 100, gray.rows / 2 - 20, 40, 40), gray.size());
        writeStats(output, images, scratchWindow, backgroundWindow);
        writeProfiles(output, images, gray.rows / 2, scratchWindow, backgroundWindow);
        saveImage(output / "filter_grid.png", makeGrid(images));

        const std::vector<int> toyValues = {200, 200, 200, 200, 200, 200, 200, 200, 200, 200,
                                            200, 200, 200, 200, 200, 200, 200, 200, 200, 200,
                                            30, 30, 30, 30, 30};
        std::vector<int> sortedToy = toyValues;
        std::sort(sortedToy.begin(), sortedToy.end());
        std::cout << "D02：灰度统计、亮度变化、中值/高斯滤波和剖面\n"
                  << "输入：" << input << "（" << gray.cols << "x" << gray.rows << "）\n"
                  << "固定划痕窗口=(" << scratchWindow.x << ',' << scratchWindow.y << ','
                  << scratchWindow.width << ',' << scratchWindow.height << ")，邻接背景窗口=("
                  << backgroundWindow.x << ',' << backgroundWindow.y << ',' << backgroundWindow.width
                  << ',' << backgroundWindow.height << ")\n"
                  << "5x5 toy 中值（20 个 200 + 5 个 30）=" << sortedToy[sortedToy.size() / 2]
                  << "；profiles.csv 使用同一行 y=" << gray.rows / 2 << "。\n"
                  << "输出目录：" << output << '\n';
        return 0;
    } catch (const std::exception& ex) {
        std::cerr << "D02 致命错误：" << ex.what() << '\n';
        return 2;
    }
}
