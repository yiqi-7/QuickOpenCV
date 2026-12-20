#include <opencv2/core.hpp>
#include <opencv2/imgcodecs.hpp>

#include <filesystem>
#include <iostream>

int main() {
    const std::filesystem::path output = std::filesystem::path("output") / "railvision_smoke.png";
    std::filesystem::create_directories(output.parent_path());

    cv::Mat source(8, 8, CV_8UC3, cv::Scalar(12, 34, 56));
    if (!cv::imwrite(output.string(), source)) {
        std::cerr << "smoke: imwrite failed\n";
        return 2;
    }
    const cv::Mat loaded = cv::imread(output.string(), cv::IMREAD_COLOR);
    if (loaded.empty() || loaded.rows != 8 || loaded.cols != 8 || loaded.type() != CV_8UC3) {
        std::cerr << "smoke: imread verification failed\n";
        return 3;
    }
    std::cout << "smoke PASS: " << loaded.cols << "x" << loaded.rows << " type=" << loaded.type() << "\n";
    return 0;
}
