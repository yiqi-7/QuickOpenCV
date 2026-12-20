// D19 完整教学示例：float32 字节回放、阶段误差比较和布局错误诊断。
// 编译运行（只依赖 C++17 标准库）：
//   g++ -std=c++17 -O2 solution.cpp -o solution && solution.exe
// 默认输出 runs/solutions/d19/parity.json、first_diff.csv、backend.txt。
//
// 该示例不假装运行真实 DCPNet/ONNX。它用教学输入完成 C 路线的 f32
// 回放，并把真实模型标为 NOT_RUN。格式一致只说明数据可以读回来；布局
// 语义仍需用独立探针检查，所以程序故意加入一次 HWC/CHW 交换来演示首差。

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <sstream>
#include <string>
#include <vector>

namespace fs = std::filesystem;

struct Tensor {
    std::string name;
    std::vector<std::int64_t> shape;
    std::string dtype = "float32";
    std::string layout = "NCHW";
    std::vector<float> values;
};

struct CompareResult {
    std::string stage;
    bool shape_ok = false;
    bool dtype_ok = false;
    bool layout_ok = false;
    bool exact_equal = false;
    bool within_tolerance = false;
    std::size_t count = 0;
    std::size_t mismatch_count = 0;
    double max_abs_diff = 0.0;
    double mean_abs_diff = 0.0;
    std::size_t first_diff_index = 0;
    float expected = 0.0f;
    float actual = 0.0f;
    std::string reason;
};

static std::size_t elementCount(const std::vector<std::int64_t>& shape) {
    std::size_t count = 1;
    for (const auto dim : shape) {
        if (dim <= 0) return 0;
        count *= static_cast<std::size_t>(dim);
    }
    return count;
}

static bool sameShape(const Tensor& a, const Tensor& b) { return a.shape == b.shape; }

// 以小端顺序保存 float32 原始字节；C++ 的 float 需满足 IEEE-754 binary32。
bool saveTensorF32(const fs::path& path, const Tensor& tensor) {
    if (tensor.values.size() != elementCount(tensor.shape)) return false;
    std::ofstream out(path, std::ios::binary);
    if (!out) return false;
    for (float value : tensor.values) {
        static_assert(sizeof(float) == 4, "本教学程序要求 32 位 float");
        std::uint32_t bits = 0;
        std::memcpy(&bits, &value, sizeof(bits));
        // 文件格式明确为 little-endian，避免把“读到了字节”误认为端序正确。
        const std::uint8_t bytes[4]{
            static_cast<std::uint8_t>(bits & 0xffu),
            static_cast<std::uint8_t>((bits >> 8) & 0xffu),
            static_cast<std::uint8_t>((bits >> 16) & 0xffu),
            static_cast<std::uint8_t>((bits >> 24) & 0xffu),
        };
        out.write(reinterpret_cast<const char*>(bytes), 4);
    }
    return static_cast<bool>(out);
}

bool loadTensorF32(const fs::path& path, const std::vector<std::int64_t>& shape,
                   Tensor& tensor, std::string& error) {
    error.clear();
    const std::size_t expected_count = elementCount(shape);
    if (expected_count == 0) {
        error = "INVALID_SHAPE";
        return false;
    }
    std::ifstream in(path, std::ios::binary);
    if (!in) {
        error = "OPEN_FAILED";
        return false;
    }
    std::vector<std::uint8_t> bytes((std::istreambuf_iterator<char>(in)), std::istreambuf_iterator<char>());
    const std::size_t expected_bytes = expected_count * 4;
    if (bytes.size() != expected_bytes) {
        error = "BYTE_LENGTH_MISMATCH expected=" + std::to_string(expected_bytes) +
                " actual=" + std::to_string(bytes.size());
        return false;
    }
    tensor.shape = shape;
    tensor.dtype = "float32";
    tensor.layout = "NCHW";
    tensor.values.resize(expected_count);
    for (std::size_t i = 0; i < expected_count; ++i) {
        const std::size_t offset = i * 4;
        const std::uint32_t bits = static_cast<std::uint32_t>(bytes[offset]) |
                                   (static_cast<std::uint32_t>(bytes[offset + 1]) << 8) |
                                   (static_cast<std::uint32_t>(bytes[offset + 2]) << 16) |
                                   (static_cast<std::uint32_t>(bytes[offset + 3]) << 24);
        std::memcpy(&tensor.values[i], &bits, sizeof(bits));
    }
    return true;
}

CompareResult compareTensor(const std::string& stage, const Tensor& expected, const Tensor& actual,
                            double atol = 1e-5, double rtol = 1e-4) {
    CompareResult result;
    result.stage = stage;
    result.shape_ok = sameShape(expected, actual);
    result.dtype_ok = expected.dtype == actual.dtype;
    result.layout_ok = expected.layout == actual.layout;
    result.count = std::min(expected.values.size(), actual.values.size());
    if (!result.shape_ok || !result.dtype_ok || !result.layout_ok) {
        result.reason = !result.shape_ok ? "SHAPE_MISMATCH" :
                        !result.dtype_ok ? "DTYPE_MISMATCH" : "LAYOUT_MISMATCH";
        return result;
    }
    if (expected.values.size() != actual.values.size()) {
        result.reason = "VALUE_COUNT_MISMATCH";
        return result;
    }
    result.exact_equal = true;
    double sum = 0.0;
    for (std::size_t i = 0; i < result.count; ++i) {
        const float left = expected.values[i];
        const float right = actual.values[i];
        const double diff = std::abs(static_cast<double>(left) - static_cast<double>(right));
        const double allowed = atol + rtol * std::abs(static_cast<double>(left));
        if (std::memcmp(&left, &right, sizeof(float)) != 0) result.exact_equal = false;
        if (diff > allowed || !std::isfinite(static_cast<double>(left)) || !std::isfinite(static_cast<double>(right))) {
            ++result.mismatch_count;
            if (result.mismatch_count == 1) {
                result.first_diff_index = i;
                result.expected = left;
                result.actual = right;
            }
        }
        result.max_abs_diff = std::max(result.max_abs_diff, diff);
        sum += diff;
    }
    result.mean_abs_diff = result.count ? sum / static_cast<double>(result.count) : 0.0;
    result.within_tolerance = result.mismatch_count == 0;
    result.reason = result.within_tolerance ? "PASS" : "VALUE_MISMATCH";
    return result;
}

static std::string jsonEscape(const std::string& value) {
    std::string out;
    for (char ch : value) {
        if (ch == '\\') out += "\\\\";
        else if (ch == '"') out += "\\\"";
        else if (ch == '\n') out += "\\n";
        else out += ch;
    }
    return out;
}

static void writeParity(const fs::path& path, const std::vector<CompareResult>& results,
                        const Tensor& tensor, const fs::path& replay_file) {
    std::ofstream out(path);
    out << "{\n";
    out << "  \"day\": \"D19\",\n";
    out << "  \"mode\": \"FIXTURE_REPLAY\",\n";
    out << "  \"dtype\": \"float32\",\n";
    out << "  \"shape\": [";
    for (std::size_t i = 0; i < tensor.shape.size(); ++i) out << (i ? ", " : "") << tensor.shape[i];
    out << "],\n";
    out << "  \"bytes_per_element\": 4,\n";
    out << "  \"replay_file\": \"" << jsonEscape(replay_file.string()) << "\",\n";
    out << "  \"real_model\": \"NOT_RUN\",\n";
    out << "  \"atol\": 1e-5,\n  \"rtol\": 1e-4,\n";
    out << "  \"stages\": [\n";
    for (std::size_t i = 0; i < results.size(); ++i) {
        const auto& item = results[i];
        out << "    {\"name\": \"" << jsonEscape(item.stage) << "\","
            << " \"shape_ok\": " << (item.shape_ok ? "true" : "false")
            << ", \"dtype_ok\": " << (item.dtype_ok ? "true" : "false")
            << ", \"layout_ok\": " << (item.layout_ok ? "true" : "false")
            << ", \"exact_equal\": " << (item.exact_equal ? "true" : "false")
            << ", \"within_tolerance\": " << (item.within_tolerance ? "true" : "false")
            << ", \"count\": " << item.count
            << ", \"mismatch_count\": " << item.mismatch_count
            << ", \"max_abs_diff\": " << std::setprecision(10) << item.max_abs_diff
            << ", \"mean_abs_diff\": " << item.mean_abs_diff
            << ", \"first_diff_index\": " << item.first_diff_index
            << ", \"reason\": \"" << jsonEscape(item.reason) << "\"}";
        out << (i + 1 == results.size() ? "\n" : ",\n");
    }
    out << "  ]\n}\n";
}

static void writeFirstDiff(const fs::path& path, const std::vector<CompareResult>& results) {
    std::ofstream out(path);
    out << "stage,shape_ok,dtype_ok,layout_ok,exact_equal,within_tolerance,mismatch_count,max_abs_diff,mean_abs_diff,first_diff_index,expected,actual,reason\n";
    out << std::setprecision(10);
    for (const auto& item : results) {
        out << item.stage << ',' << (item.shape_ok ? "true" : "false") << ','
            << (item.dtype_ok ? "true" : "false") << ',' << (item.layout_ok ? "true" : "false") << ','
            << (item.exact_equal ? "true" : "false") << ',' << (item.within_tolerance ? "true" : "false") << ','
            << item.mismatch_count << ',' << item.max_abs_diff << ',' << item.mean_abs_diff << ','
            << item.first_diff_index << ',' << item.expected << ',' << item.actual << ',' << item.reason << '\n';
    }
}

int main() {
    const fs::path output = fs::path("runs") / "solutions" / "d19";
    fs::create_directories(output);
    const std::vector<std::int64_t> shape{1, 2, 2, 2};
    Tensor python_input{"probe_input", shape, "float32", "NCHW",
                       {0.0f, 1.0f, 255.0f, 256.0f, 1000.0f, -1.0f, 0.25f, 0.75f}};
    const fs::path raw_path = output / "probe_input.f32";
    if (!saveTensorF32(raw_path, python_input)) {
        std::cerr << "无法写入 float32 回放文件\n";
        return 1;
    }

    Tensor replay;
    std::string load_error;
    if (!loadTensorF32(raw_path, shape, replay, load_error)) {
        std::cerr << "无法读取 float32 回放文件：" << load_error << '\n';
        return 1;
    }
    replay.name = "cpp_replay";
    const auto exact = compareTensor("input_f32_replay", python_input, replay);

    // 模拟常见 HWC/CHW 错误：形状仍相同，但元素语义顺序变了。
    Tensor layout_wrong = replay;
    layout_wrong.name = "wrong_layout_probe";
    layout_wrong.values = {0.0f, 255.0f, 1.0f, 256.0f, 1000.0f, 0.25f, -1.0f, 0.75f};
    layout_wrong.layout = "NCHW"; // 元数据伪装成相同布局，数值比较会揭露首差。
    const auto wrong = compareTensor("layout_probe_wrong_order", python_input, layout_wrong);

    // 仅用于展示格式检查不等于模型语义；真实网络没有被调用。
    CompareResult real_model;
    real_model.stage = "DCPNet_real_model";
    real_model.reason = "NOT_RUN";
    real_model.shape_ok = false;
    real_model.dtype_ok = false;
    real_model.layout_ok = false;

    std::vector<CompareResult> results{exact, wrong, real_model};
    writeParity(output / "parity.json", results, python_input, raw_path);
    writeFirstDiff(output / "first_diff.csv", results);
    std::ofstream backend(output / "backend.txt");
    backend << "backend=TEACHING_F32_REPLAY\n";
    backend << "precision=float32\n";
    backend << "replay=exact byte round-trip\n";
    backend << "real_model=NOT_RUN\n";
    backend << "note=ONNX/PyTorch backend is intentionally not invoked by this standalone lesson.\n";

    std::cout << "D19 float32 回放完成：" << exact.count << " 个元素按原始字节精确回放，"
              << (exact.exact_equal ? "通过" : "失败") << "。\n";
    std::cout << "故意交换布局后的首差索引：" << wrong.first_diff_index
              << "，误差像素/元素 " << wrong.mismatch_count << "，已被检测。\n";
    std::cout << "真实 DCPNet 后端：NOT_RUN（本课完成可复现的教学回放）。\n";
    std::cout << "结果已保存到：" << fs::absolute(output).string() << "\n";
    return 0;
}
