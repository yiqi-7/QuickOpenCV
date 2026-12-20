// D01 学生练习：从一张图到一批图
// 目标：在不让坏图中断批处理的前提下，保存 raw/gray/mask/overlay 和 batch.csv。
#include <opencv2/imgcodecs.hpp>
#include <opencv2/imgproc.hpp>

#include <filesystem>
#include <fstream>
#include <iostream>
#include <optional>
#include <string>

struct Frame {
    std::string id;
    std::filesystem::path source;
    cv::Mat image;
};

// TODO(D01/loadFrame): 读取彩色图，检查 empty、尺寸、通道和 type。
std::optional<Frame> loadFrame(const std::string& id, const std::filesystem::path& path) {
    (void)id;
    (void)path;
    std::cout << "TODO(D01/loadFrame): imread + empty/type check\n";
    return std::nullopt;
}

// TODO(D01/makePreview): 从 ROI 生成 gray、mask、overlay，并把掩膜回贴到整图坐标。
bool makePreview(const Frame& frame, const cv::Rect& roi, const std::filesystem::path& output_dir) {
    (void)frame;
    (void)roi;
    (void)output_dir;
    std::cout << "TODO(D01/makePreview): gray/mask/overlay\n";
    return false;
}

// TODO(D01/runBatch): 逐行读取 manifest.csv；成功写一行，坏图写 READ_ERROR/REVIEW 后继续。
int runBatch(const std::filesystem::path& manifest, const std::filesystem::path& output_dir) {
    (void)manifest;
    (void)output_dir;
    std::cout << "TODO(D01/runBatch): process manifest rows without aborting\n";
    return 0;
}

int main(int argc, char** argv) {
    const std::filesystem::path manifest = argc > 1 ? argv[1] : "data/demo/manifest.csv";
    const std::filesystem::path output_dir = argc > 2 ? argv[2] : "output/d01_student";
    return runBatch(manifest, output_dir);
}
