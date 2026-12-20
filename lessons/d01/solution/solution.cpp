// D01：从清单到可追溯的批处理结果
// 独立 C++17/OpenCV 教学程序。默认从仓库根目录读取 data/demo，结果写入 runs/solutions/d01。
// 运行示例：solution.exe [manifest.csv] [output_dir] [--all]

#include <opencv2/imgcodecs.hpp>
#include <opencv2/imgproc.hpp>

#include <algorithm>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <map>
#include <optional>
#include <sstream>
#include <string>
#include <vector>

namespace fs = std::filesystem;

struct ManifestRow {
    std::string id;
    std::string split;
    std::string rgb;
    std::string trueLabel;
};

struct Frame {
    std::string id;
    fs::path source;
    cv::Mat image;
};

struct PreviewInfo {
    bool ok = false;
    int candidatePixels = 0;
    cv::Rect roi{};
    std::string error;
};

std::vector<std::string> splitCsv(const std::string& line) {
    std::vector<std::string> fields;
    std::string current;
    bool quoted = false;
    for (char ch : line) {
        if (ch == '"') {
            quoted = !quoted;
        } else if (ch == ',' && !quoted) {
            fields.push_back(current);
            current.clear();
        } else {
            current.push_back(ch);
        }
    }
    fields.push_back(current);
    return fields;
}

std::map<std::string, std::size_t> headerMap(const std::vector<std::string>& header) {
    std::map<std::string, std::size_t> result;
    for (std::size_t i = 0; i < header.size(); ++i) {
        result[header[i]] = i;
    }
    return result;
}

std::string fieldAt(const std::vector<std::string>& fields,
                    const std::map<std::string, std::size_t>& columns,
                    const std::string& name) {
    const auto it = columns.find(name);
    if (it == columns.end() || it->second >= fields.size()) {
        return {};
    }
    return fields[it->second];
}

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

bool ensureDirectory(const fs::path& directory) {
    std::error_code ec;
    fs::create_directories(directory, ec);
    if (ec) {
        std::cerr << "无法创建目录 " << directory << "：" << ec.message() << '\n';
        return false;
    }
    return true;
}

bool writeImage(const fs::path& path, const cv::Mat& image) {
    if (image.empty()) {
        std::cerr << "拒绝写出空图像：" << path << '\n';
        return false;
    }
    if (!ensureDirectory(path.parent_path())) {
        return false;
    }
    try {
        if (!cv::imwrite(path.string(), image)) {
            std::cerr << "写图失败：" << path << '\n';
            return false;
        }
    } catch (const cv::Exception& ex) {
        std::cerr << "写图异常 " << path << "：" << ex.what() << '\n';
        return false;
    }
    return true;
}

std::vector<ManifestRow> readManifest(const fs::path& manifest, bool includeAll) {
    std::ifstream input(manifest);
    if (!input) {
        throw std::runtime_error("无法打开清单：" + manifest.string());
    }
    std::string line;
    if (!std::getline(input, line)) {
        throw std::runtime_error("清单为空：" + manifest.string());
    }
    const auto columns = headerMap(splitCsv(line));
    std::vector<ManifestRow> rows;
    while (std::getline(input, line)) {
        if (line.empty()) {
            continue;
        }
        const auto fields = splitCsv(line);
        ManifestRow row;
        row.id = fieldAt(fields, columns, "id");
        row.split = fieldAt(fields, columns, "split");
        row.rgb = fieldAt(fields, columns, "rgb");
        row.trueLabel = fieldAt(fields, columns, "true_label");
        if (row.id.empty() || row.rgb.empty()) {
            std::cerr << "跳过缺少 id/rgb 的清单行：" << line << '\n';
            continue;
        }
        if (includeAll || row.split == "dev") {
            rows.push_back(row);
        }
    }
    return rows;
}

std::vector<ManifestRow> readFaults(const fs::path& faults) {
    std::ifstream input(faults);
    if (!input) {
        return {};
    }
    std::string line;
    if (!std::getline(input, line)) {
        return {};
    }
    const auto columns = headerMap(splitCsv(line));
    std::vector<ManifestRow> rows;
    while (std::getline(input, line)) {
        if (line.empty()) {
            continue;
        }
        const auto fields = splitCsv(line);
        ManifestRow row;
        row.id = fieldAt(fields, columns, "id");
        row.rgb = fieldAt(fields, columns, "rgb");
        row.split = "fault";
        row.trueLabel = fieldAt(fields, columns, "expected_label");
        if (!row.id.empty() && !row.rgb.empty()) {
            rows.push_back(row);
        }
    }
    return rows;
}

std::optional<Frame> loadFrame(const ManifestRow& row, const fs::path& manifestDirectory) {
    const fs::path source = manifestDirectory / row.rgb;
    cv::Mat image;
    try {
        image = cv::imread(source.string(), cv::IMREAD_COLOR);
    } catch (const cv::Exception& ex) {
        std::cerr << "读取图像异常 [" << row.id << "]：" << ex.what() << '\n';
        return std::nullopt;
    }
    if (image.empty()) {
        std::cerr << "读取图像失败 [" << row.id << "]：" << source << '\n';
        return std::nullopt;
    }
    std::cout << "  [" << row.id << "] " << image.cols << "x" << image.rows
              << "，通道=" << image.channels() << "，type=" << image.type() << '\n';
    return Frame{row.id, source, image};
}

PreviewInfo makePreview(const Frame& frame, const cv::Rect& requestedRoi,
                        const fs::path& outputDirectory) {
    PreviewInfo info;
    if (frame.image.empty()) {
        info.error = "输入图像为空";
        return info;
    }
    const cv::Rect imageBounds(0, 0, frame.image.cols, frame.image.rows);
    const cv::Rect roi = requestedRoi & imageBounds;
    if (roi.width <= 0 || roi.height <= 0) {
        info.error = "ROI 与图像没有有效交集";
        return info;
    }
    cv::Mat gray;
    try {
        cv::cvtColor(frame.image, gray, cv::COLOR_BGR2GRAY);
    } catch (const cv::Exception& ex) {
        info.error = std::string("灰度转换失败：") + ex.what();
        return info;
    }
    cv::Mat grayRoi = gray(roi);
    cv::Mat mask;
    cv::threshold(grayRoi, mask, 100.0, 255.0, cv::THRESH_BINARY_INV);
    cv::Mat fullMask = cv::Mat::zeros(gray.size(), CV_8UC1);
    mask.copyTo(fullMask(roi));

    cv::Mat overlay = frame.image.clone();
    cv::Mat overlayRoi = overlay(roi);
    overlayRoi.setTo(cv::Scalar(0, 0, 255), mask);

    const fs::path itemDirectory = outputDirectory / frame.id;
    bool saved = true;
    saved = writeImage(itemDirectory / "raw.png", frame.image) && saved;
    saved = writeImage(itemDirectory / "gray.png", gray) && saved;
    // mask.png 保留 ROI 尺寸，便于讲解局部坐标；mask_full.png 用于核对回贴偏移。
    saved = writeImage(itemDirectory / "mask.png", mask) && saved;
    saved = writeImage(itemDirectory / "mask_full.png", fullMask) && saved;
    saved = writeImage(itemDirectory / "overlay.png", overlay) && saved;
    info.ok = saved;
    info.candidatePixels = cv::countNonZero(mask);
    info.roi = roi;
    if (!saved) {
        info.error = "至少一个结果文件写出失败";
    }
    return info;
}

std::string csvEscape(const std::string& value) {
    if (value.find_first_of(",\"") == std::string::npos) {
        return value;
    }
    const std::string escaped = value;
    std::string result = "\"";
    for (char ch : escaped) {
        if (ch == '"') {
            result += "\"\"";
        } else {
            result.push_back(ch);
        }
    }
    result += '"';
    return result;
}

int runBatch(const fs::path& manifest, const fs::path& outputDirectory, bool includeAll) {
    if (!ensureDirectory(outputDirectory)) {
        return 2;
    }
    const std::vector<ManifestRow> manifestRows = readManifest(manifest, includeAll);
    std::vector<ManifestRow> rows = manifestRows;
    const auto faults = readFaults(manifest.parent_path() / "faults.csv");
    rows.insert(rows.end(), faults.begin(), faults.end());

    std::ofstream csv(outputDirectory / "batch.csv", std::ios::trunc);
    if (!csv) {
        throw std::runtime_error("无法创建 batch.csv：" + (outputDirectory / "batch.csv").string());
    }
    csv << "id,split,source,status,review,true_label,rows,cols,channels,type,roi_x,roi_y,roi_w,roi_h,candidate_pixels,note\n";

    const cv::Rect defaultRoi(100, 40, 440, 400);
    int successCount = 0;
    int readErrorCount = 0;
    int writeErrorCount = 0;
    for (const ManifestRow& row : rows) {
        const fs::path source = manifest.parent_path() / row.rgb;
        const auto frame = loadFrame(row, manifest.parent_path());
        if (!frame) {
            ++readErrorCount;
            csv << csvEscape(row.id) << ',' << row.split << ',' << csvEscape(source.generic_string())
                << ",READ_ERROR,REVIEW," << csvEscape(row.trueLabel)
                << ",0,0,0,0,0,0,0,0,0,imread_empty\n";
            continue;
        }
        const PreviewInfo preview = makePreview(*frame, defaultRoi, outputDirectory);
        const cv::Rect roi = preview.roi;
        const std::string status = preview.ok ? "SUCCESS" : "WRITE_ERROR";
        const std::string review = preview.ok ? "PENDING" : "REVIEW";
        if (preview.ok) {
            ++successCount;
        } else {
            ++writeErrorCount;
        }
        csv << csvEscape(row.id) << ',' << row.split << ',' << csvEscape(frame->source.generic_string())
            << ',' << status << ',' << review << ',' << csvEscape(row.trueLabel) << ','
            << frame->image.rows << ',' << frame->image.cols << ',' << frame->image.channels() << ','
            << frame->image.type() << ',' << roi.x << ',' << roi.y << ',' << roi.width << ','
            << roi.height << ',' << preview.candidatePixels << ','
            << csvEscape(preview.ok ? "preview_only" : preview.error) << '\n';
    }

    std::cout << "D01 完成：清单输入 " << rows.size() << " 条，成功读取/写出 " << successCount
              << " 条，读取失败 " << readErrorCount << " 条，写出失败 " << writeErrorCount << " 条。\n"
              << "结果目录：" << outputDirectory << "\n"
              << "batch.csv 已记录每一条输入；成功样本 review=PENDING，坏图 review=REVIEW。\n";
    // 独立故障样本是本课的预期输入：记录 READ_ERROR/REVIEW，但不把它当作程序崩溃。
    return writeErrorCount == 0 ? 0 : 1;
}

int main(int argc, char** argv) {
    try {
        const fs::path root = findRepoRoot();
        const fs::path manifest = argc > 1 ? resolvePath(argv[1], root)
                                           : root / "data" / "demo" / "manifest.csv";
        const fs::path output = argc > 2 ? resolvePath(argv[2], root)
                                         : root / "runs" / "solutions" / "d01";
        bool includeAll = false;
        for (int i = 1; i < argc; ++i) {
            if (std::string(argv[i]) == "--all") {
                includeAll = true;
            }
        }
        std::cout << "D01：读取清单、坏图留痕、ROI 预览和 CSV 汇总\n"
                  << "清单：" << manifest << "\n";
        return runBatch(manifest, output, includeAll);
    } catch (const std::exception& ex) {
        std::cerr << "D01 致命错误：" << ex.what() << '\n';
        return 2;
    }
}
