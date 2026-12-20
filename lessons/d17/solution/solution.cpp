// D17 完整教学示例：恢复分数图、二值化、最大连通域和图像级判定。
// 编译运行（无需 OpenCV）：
//   g++ -std=c++17 -O2 solution.cpp -o solution && solution.exe
// 默认输出 runs/solutions/d17/{classic.csv,model.csv,side_by_side.png}。
//
// 课程要点：两条路线共用同一个面积判定接口，但保留各自的分数阈值；
// 失败状态优先进入 REVIEW，不能用“面积 0”掩盖 NaN、形状错误或缺失输入。

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <queue>
#include <sstream>
#include <string>
#include <tuple>
#include <vector>
#include <filesystem>

static const std::string OUTPUT_DIR = "runs/solutions/d17";

static void ensureOutputDir() {
#ifdef _WIN32
    std::system("if not exist runs\\solutions\\d17 mkdir runs\\solutions\\d17 >nul 2>nul");
#else
    std::system("mkdir -p runs/solutions/d17 >/dev/null 2>/dev/null");
#endif
}

struct ScoreMap {
    int rows = 0;
    int cols = 0;
    std::vector<float> values;
    bool present = true;
    std::string error;

    float at(int r, int c) const { return values[static_cast<std::size_t>(r * cols + c)]; }
};

struct RestoreMeta {
    int crop_x = 0;
    int crop_y = 0;
    int crop_w = 0;
    int crop_h = 0;
    int eval_rows = 0;
    int eval_cols = 0;
};

struct Classification {
    std::string input_status = "OK";
    int max_area = 0;
    int threshold_area = 10;
    float score_threshold = 0.5f;
    std::string prediction = "REVIEW";
    std::string status = "REVIEW";
    std::string reason;
    std::vector<std::uint8_t> mask;
};

struct Sample {
    std::string id;
    std::string true_label;
    ScoreMap classic;
    ScoreMap model_probability;
};

static bool finite(float x) { return std::isfinite(static_cast<double>(x)); }

// 将网络输出的有效 crop 区域恢复到统一评估网格。连续分数使用双线性插值。
ScoreMap restoreScore(const ScoreMap& source, const RestoreMeta& meta) {
    if (!source.present) {
        return {0, 0, {}, false, "MISSING_SCORE"};
    }
    if (source.rows <= 0 || source.cols <= 0 ||
        source.values.size() != static_cast<std::size_t>(source.rows * source.cols)) {
        return {0, 0, {}, false, "SHAPE_MISMATCH"};
    }
    if (meta.crop_x < 0 || meta.crop_y < 0 || meta.crop_w <= 0 || meta.crop_h <= 0 ||
        meta.crop_x + meta.crop_w > source.cols || meta.crop_y + meta.crop_h > source.rows ||
        meta.eval_rows <= 0 || meta.eval_cols <= 0) {
        return {0, 0, {}, false, "INVALID_RESTORE_META"};
    }

    ScoreMap out;
    out.rows = meta.eval_rows;
    out.cols = meta.eval_cols;
    out.values.resize(static_cast<std::size_t>(out.rows * out.cols));
    for (int r = 0; r < out.rows; ++r) {
        const float sy = (out.rows == 1) ? 0.0f :
            static_cast<float>(r) * static_cast<float>(meta.crop_h - 1) / static_cast<float>(out.rows - 1);
        const int y0 = std::clamp(static_cast<int>(std::floor(sy)), 0, meta.crop_h - 1);
        const int y1 = std::min(y0 + 1, meta.crop_h - 1);
        const float fy = sy - static_cast<float>(y0);
        for (int c = 0; c < out.cols; ++c) {
            const float sx = (out.cols == 1) ? 0.0f :
                static_cast<float>(c) * static_cast<float>(meta.crop_w - 1) / static_cast<float>(out.cols - 1);
            const int x0 = std::clamp(static_cast<int>(std::floor(sx)), 0, meta.crop_w - 1);
            const int x1 = std::min(x0 + 1, meta.crop_w - 1);
            const float fx = sx - static_cast<float>(x0);
            auto value = [&](int yy, int xx) {
                return source.at(meta.crop_y + yy, meta.crop_x + xx);
            };
            const float top = value(y0, x0) * (1.0f - fx) + value(y0, x1) * fx;
            const float bottom = value(y1, x0) * (1.0f - fx) + value(y1, x1) * fx;
            out.values[static_cast<std::size_t>(r * out.cols + c)] = top * (1.0f - fy) + bottom * fy;
        }
    }
    return out;
}

std::vector<std::uint8_t> binarizeScore(const ScoreMap& score, float threshold, std::string& error) {
    error.clear();
    if (!score.present || score.rows <= 0 || score.cols <= 0 ||
        score.values.size() != static_cast<std::size_t>(score.rows * score.cols)) {
        error = score.error.empty() ? "INVALID_SCORE" : score.error;
        return {};
    }
    std::vector<std::uint8_t> mask(score.values.size(), 0);
    for (std::size_t i = 0; i < score.values.size(); ++i) {
        if (!finite(score.values[i])) {
            error = "NAN_SCORE";
            return {};
        }
        mask[i] = static_cast<std::uint8_t>(score.values[i] >= threshold);
    }
    return mask;
}

int maxConnectedArea(const std::vector<std::uint8_t>& mask, int rows, int cols) {
    if (rows <= 0 || cols <= 0 || mask.size() != static_cast<std::size_t>(rows * cols)) return 0;
    std::vector<std::uint8_t> visited(mask.size(), 0);
    int best = 0;
    const std::array<int, 4> dr{1, -1, 0, 0};
    const std::array<int, 4> dc{0, 0, 1, -1};
    for (int r = 0; r < rows; ++r) {
        for (int c = 0; c < cols; ++c) {
            const int start = r * cols + c;
            if (!mask[static_cast<std::size_t>(start)] || visited[static_cast<std::size_t>(start)]) continue;
            std::queue<std::pair<int, int>> queue;
            queue.push({r, c});
            visited[static_cast<std::size_t>(start)] = 1;
            int area = 0;
            while (!queue.empty()) {
                auto [cr, cc] = queue.front();
                queue.pop();
                ++area;
                for (std::size_t k = 0; k < dr.size(); ++k) {
                    const int nr = cr + dr[k];
                    const int nc = cc + dc[k];
                    if (nr < 0 || nr >= rows || nc < 0 || nc >= cols) continue;
                    const int next = nr * cols + nc;
                    if (mask[static_cast<std::size_t>(next)] && !visited[static_cast<std::size_t>(next)]) {
                        visited[static_cast<std::size_t>(next)] = 1;
                        queue.push({nr, nc});
                    }
                }
            }
            best = std::max(best, area);
        }
    }
    return best;
}

Classification evaluateImage(const ScoreMap& score, float score_threshold, int area_threshold) {
    Classification result;
    result.score_threshold = score_threshold;
    result.threshold_area = area_threshold;
    std::string error;
    result.mask = binarizeScore(score, score_threshold, error);
    if (!error.empty()) {
        result.input_status = error;
        result.status = "REVIEW";
        result.prediction = "REVIEW";
        result.reason = "输入分数图无效，先复核输入：" + error;
        return result;
    }
    result.max_area = maxConnectedArea(result.mask, score.rows, score.cols);
    if (result.max_area >= area_threshold) {
        result.prediction = "NG";
        result.status = "AUTO";
        result.reason = "最大连通域面积 >= 阈值";
    } else {
        result.prediction = "OK";
        result.status = "AUTO";
        result.reason = "最大连通域面积 < 阈值";
    }
    return result;
}

static ScoreMap makeMap(int rows, int cols, const std::vector<std::pair<int, int>>& foreground,
                        float foreground_value, float background_value) {
    ScoreMap score;
    score.rows = rows;
    score.cols = cols;
    score.values.assign(static_cast<std::size_t>(rows * cols), background_value);
    for (auto [r, c] : foreground) {
        if (r >= 0 && r < rows && c >= 0 && c < cols) score.values[static_cast<std::size_t>(r * cols + c)] = foreground_value;
    }
    return score;
}

static Sample fixtureSample(const std::string& id, const std::string& label,
                            const std::vector<std::pair<int, int>>& foreground,
                            bool inject_nan = false) {
    Sample sample;
    sample.id = id;
    sample.true_label = label;
    sample.classic = makeMap(8, 8, foreground, 1.0f, 0.0f);
    sample.model_probability = makeMap(8, 8, foreground, 0.92f, 0.08f);
    if (inject_nan && !sample.model_probability.values.empty()) {
        sample.model_probability.values[3] = std::numeric_limits<float>::quiet_NaN();
    }
    return sample;
}

// 生成一个无第三方库的最小 RGB PNG，便于课程在干净环境直接运行。
static std::uint32_t crc32(const std::vector<std::uint8_t>& bytes) {
    std::uint32_t crc = 0xffffffffu;
    for (std::uint8_t byte : bytes) {
        crc ^= byte;
        for (int bit = 0; bit < 8; ++bit) crc = (crc >> 1) ^ (0xedb88320u & (-(static_cast<int>(crc & 1))));
    }
    return ~crc;
}

static std::uint32_t adler32(const std::vector<std::uint8_t>& bytes) {
    std::uint32_t a = 1, b = 0;
    for (std::uint8_t byte : bytes) {
        a = (a + byte) % 65521u;
        b = (b + a) % 65521u;
    }
    return (b << 16) | a;
}

static void appendU32(std::vector<std::uint8_t>& target, std::uint32_t value) {
    target.push_back(static_cast<std::uint8_t>((value >> 24) & 0xff));
    target.push_back(static_cast<std::uint8_t>((value >> 16) & 0xff));
    target.push_back(static_cast<std::uint8_t>((value >> 8) & 0xff));
    target.push_back(static_cast<std::uint8_t>(value & 0xff));
}

static void appendChunk(std::vector<std::uint8_t>& png, const char* type,
                        const std::vector<std::uint8_t>& data) {
    appendU32(png, static_cast<std::uint32_t>(data.size()));
    std::vector<std::uint8_t> crc_data(type, type + 4);
    crc_data.insert(crc_data.end(), data.begin(), data.end());
    png.insert(png.end(), crc_data.begin(), crc_data.begin() + 4);
    png.insert(png.end(), data.begin(), data.end());
    appendU32(png, crc32(crc_data));
    // The four type bytes were inserted above before data; no further action needed.
}

static bool writeRgbPng(const std::string& path, int width, int height,
                        const std::vector<std::array<std::uint8_t, 3>>& pixels) {
    if (width <= 0 || height <= 0 || pixels.size() != static_cast<std::size_t>(width * height)) return false;
    std::vector<std::uint8_t> png{137, 80, 78, 71, 13, 10, 26, 10};
    std::vector<std::uint8_t> ihdr;
    appendU32(ihdr, static_cast<std::uint32_t>(width));
    appendU32(ihdr, static_cast<std::uint32_t>(height));
    ihdr.insert(ihdr.end(), {8, 2, 0, 0, 0}); // 8-bit RGB, no interlace
    appendChunk(png, "IHDR", ihdr);

    std::vector<std::uint8_t> raw;
    raw.reserve(static_cast<std::size_t>(height) * (1 + width * 3));
    for (int r = 0; r < height; ++r) {
        raw.push_back(0); // filter type None
        for (int c = 0; c < width; ++c) {
            const auto& pixel = pixels[static_cast<std::size_t>(r * width + c)];
            raw.insert(raw.end(), pixel.begin(), pixel.end());
        }
    }
    // zlib stream with stored DEFLATE blocks, so no dependency on libpng/zlib.
    std::vector<std::uint8_t> compressed{0x78, 0x01};
    std::size_t offset = 0;
    while (offset < raw.size()) {
        const std::size_t remaining = raw.size() - offset;
        const std::size_t block_size = std::min<std::size_t>(remaining, 65535);
        const bool final_block = offset + block_size == raw.size();
        compressed.push_back(final_block ? 1 : 0);
        const std::uint16_t length = static_cast<std::uint16_t>(block_size);
        const std::uint16_t inverse = static_cast<std::uint16_t>(~length);
        compressed.push_back(static_cast<std::uint8_t>(length & 0xff));
        compressed.push_back(static_cast<std::uint8_t>((length >> 8) & 0xff));
        compressed.push_back(static_cast<std::uint8_t>(inverse & 0xff));
        compressed.push_back(static_cast<std::uint8_t>((inverse >> 8) & 0xff));
        compressed.insert(compressed.end(), raw.begin() + static_cast<std::ptrdiff_t>(offset),
                          raw.begin() + static_cast<std::ptrdiff_t>(offset + block_size));
        offset += block_size;
    }
    appendU32(compressed, adler32(raw));
    appendChunk(png, "IDAT", compressed);
    appendChunk(png, "IEND", {});
    std::ofstream out(path, std::ios::binary);
    out.write(reinterpret_cast<const char*>(png.data()), static_cast<std::streamsize>(png.size()));
    return static_cast<bool>(out);
}

static void writeCsv(const std::string& path, const std::vector<std::tuple<std::string, std::string, Classification>>& rows) {
    std::ofstream out(path);
    out << "id,true_label,input_status,max_component_area,area_threshold,score_threshold,prediction,status,reason\n";
    for (const auto& [id, label, result] : rows) {
        out << id << ',' << label << ',' << result.input_status << ',' << result.max_area << ','
            << result.threshold_area << ',' << std::fixed << std::setprecision(3) << result.score_threshold << ','
            << result.prediction << ',' << result.status << ",\"" << result.reason << "\"\n";
    }
}

int main() {
    const std::string output = OUTPUT_DIR;
    ensureOutputDir();

    // S001 的两块前景分别为 7 和 8 像素，验证“最大块”而不是总面积规则。
    std::vector<std::pair<int, int>> seven;
    for (int c = 0; c < 7; ++c) seven.emplace_back(0, c);
    std::vector<std::pair<int, int>> eight;
    for (int r = 4; r < 6; ++r) for (int c = 4; c < 8; ++c) eight.emplace_back(r, c);
    auto two_components = seven;
    two_components.insert(two_components.end(), eight.begin(), eight.end());

    std::vector<std::pair<int, int>> twelve;
    for (int r = 1; r < 4; ++r) for (int c = 1; c < 5; ++c) twelve.emplace_back(r, c);
    std::vector<std::pair<int, int>> small;
    small.emplace_back(6, 1);
    small.emplace_back(6, 2);
    small.emplace_back(7, 1);

    std::vector<Sample> samples{
        fixtureSample("S001", "OK", two_components),
        fixtureSample("S002", "NG", twelve),
        fixtureSample("S003", "OK", small, true), // model 分数含 NaN，必须 REVIEW
    };

    const RestoreMeta meta{0, 0, 8, 8, 8, 8};
    const int area_threshold = 10;
    const float classic_threshold = 0.5f;
    const float model_threshold = 0.5f;
    std::vector<std::tuple<std::string, std::string, Classification>> classic_rows;
    std::vector<std::tuple<std::string, std::string, Classification>> model_rows;
    std::vector<std::pair<Classification, Classification>> paired;

    for (const auto& sample : samples) {
        const auto classic_restored = restoreScore(sample.classic, meta);
        const auto model_restored = restoreScore(sample.model_probability, meta);
        auto classic = evaluateImage(classic_restored, classic_threshold, area_threshold);
        auto model = evaluateImage(model_restored, model_threshold, area_threshold);
        classic_rows.emplace_back(sample.id, sample.true_label, classic);
        model_rows.emplace_back(sample.id, sample.true_label, model);
        paired.emplace_back(std::move(classic), std::move(model));
    }
    writeCsv(output + "/classic.csv", classic_rows);
    writeCsv(output + "/model.csv", model_rows);

    // 可视化：每个样本左边经典法、右边模型法；前景 NG 红色，背景深灰。
    const int tile_w = 8;
    const int tile_h = 8;
    const int width = static_cast<int>(samples.size()) * tile_w * 2;
    const int height = tile_h;
    std::vector<std::array<std::uint8_t, 3>> pixels(static_cast<std::size_t>(width * height), {30, 30, 30});
    auto paint = [&](int x0, const Classification& result) {
        for (int r = 0; r < tile_h; ++r) {
            for (int c = 0; c < tile_w; ++c) {
                const bool on = !result.mask.empty() && result.mask[static_cast<std::size_t>(r * tile_w + c)] != 0;
                auto& pixel = pixels[static_cast<std::size_t>(r * width + x0 + c)];
                pixel = on ? std::array<std::uint8_t, 3>{220, 55, 55}
                           : std::array<std::uint8_t, 3>{45, 45, 45};
                if (result.status == "REVIEW") pixel = {220, 180, 40};
            }
        }
    };
    for (std::size_t i = 0; i < paired.size(); ++i) {
        const int x = static_cast<int>(i) * tile_w * 2;
        paint(x, paired[i].first);
        paint(x + tile_w, paired[i].second);
    }
    writeRgbPng(output + "/side_by_side.png", width, height, pixels);

    std::cout << "D17 图像级判定完成：统一评估网格 8x8，面积阈值 T=" << area_threshold << "。\n";
    std::cout << "S001 两个连通块面积为 7 和 8，最大块规则判定 OK；S002 判定 NG。\n";
    std::cout << "S003 模型含 NaN，状态优先为 REVIEW。\n";
    std::cout << "结果已保存到：" << std::filesystem::absolute(output).string() << "\n";
    return 0;
}
