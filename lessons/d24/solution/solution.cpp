// D24 可独立运行教学源码：四输入两分钟演示调度。
// 编译：g++ -std=c++17 -O2 solution.cpp -o solution
// 运行：./solution [--output runs/solutions/d24]
// 默认数据是 DEMO/FIXTURE/TEACHING，不把模拟结果宣称为产线能力。

#include <chrono>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

namespace fs = std::filesystem;
struct InputCase {
    std::string id, kind, path, method;
    bool readable;
    bool located;
    double max_area;
    double threshold;
    std::string roi;
    std::string truth;
};
struct Result {
    InputCase input;
    std::string status; // OK / NG / REVIEW
    std::string reason;
    double elapsed_ms;
};

static std::string csv_escape(const std::string& text) {
    if (text.find_first_of(",\"\n") == std::string::npos) return text;
    std::string out = "\"";
    for (char c : text) out += c == '\"' ? "\"\"" : std::string(1, c);
    return out + '"';
}

static Result inspectOne(const InputCase& input) {
    const auto start = std::chrono::steady_clock::now();
    Result result{input, "REVIEW", "", 0.0};
    if (!input.readable) {
        result.reason = "读图失败：输入文件损坏或不可解码，禁止自动放行";
    } else if (!input.located) {
        result.reason = "ROI 定位失败：没有可靠定位框，进入人工复核";
    } else if (input.max_area >= input.threshold) {
        result.status = "NG";
        result.reason = "连通域面积达到缺陷阈值";
    } else if (input.kind == "tiny_defect") {
        result.reason = "候选缺陷小于自动判定安全范围，保留 REVIEW";
    } else {
        result.status = "OK";
        result.reason = "ROI 有效且最大连通域低于阈值";
    }
    const auto end = std::chrono::steady_clock::now();
    result.elapsed_ms = std::chrono::duration<double, std::milli>(end - start).count();
    return result;
}

static std::vector<InputCase> demo_inputs() {
    return {
        {"normal-001", "normal", "fixtures/normal-001.png", "threshold+connected_component", true, true, 2.0, 10.0, "x=20,y=20,w=60,h=40", "OK"},
        {"obvious-002", "obvious_defect", "fixtures/obvious-002.png", "threshold+connected_component", true, true, 120.0, 10.0, "x=20,y=20,w=60,h=40", "NG"},
        {"tiny-003", "tiny_defect", "fixtures/tiny-003.png", "threshold+connected_component", true, true, 8.0, 10.0, "x=20,y=20,w=60,h=40", "REVIEW"},
        {"broken-004", "broken_or_unlocated", "fixtures/broken-004.png", "read+locate", false, false, 0.0, 10.0, "NONE", "REVIEW"},
    };
}

static fs::path output_path(int argc, char** argv) {
    fs::path output = fs::path("runs/solutions/d24");
    for (int i = 1; i < argc; ++i) {
        std::string arg = argv[i];
        if (arg == "--output" && i + 1 < argc) output = argv[++i];
        if (arg == "--help" || arg == "-h") {
            std::cout << "用法：solution [--output 输出目录]\n";
            std::exit(0);
        }
    }
    return output;
}

static void write_manifest(const fs::path& path, const std::vector<Result>& results) {
    std::ofstream out(path);
    out << "id,kind,input_path,readable,located,method,roi,max_area,threshold,status,reason,elapsed_ms,label\n";
    out << std::fixed << std::setprecision(3);
    for (const auto& item : results) {
        const auto& in = item.input;
        out << csv_escape(in.id) << ',' << csv_escape(in.kind) << ',' << csv_escape(in.path) << ','
            << (in.readable ? "true" : "false") << ',' << (in.located ? "true" : "false") << ','
            << csv_escape(in.method) << ',' << csv_escape(in.roi) << ',' << in.max_area << ','
            << in.threshold << ',' << item.status << ',' << csv_escape(item.reason) << ','
            << item.elapsed_ms << ",DEMO/FIXTURE/TEACHING\n";
    }
}

static void write_log(const fs::path& path, const std::vector<Result>& results) {
    std::ofstream out(path);
    out << "D24 demo log | label=DEMO/FIXTURE/TEACHING | wall_clock=NOT_RUN\n";
    for (const auto& item : results) {
        out << item.input.id << " | status=" << item.status << " | method=" << item.input.method
            << " | roi=" << item.input.roi << " | max_area=" << item.input.max_area
            << " | threshold=" << item.input.threshold << " | elapsed_ms=" << std::fixed << std::setprecision(3)
            << item.elapsed_ms << " | reason=" << item.reason << " | detail=demo_manifest.csv\n";
    }
}

static void write_sheet(const fs::path& path, const std::vector<Result>& results) {
    std::size_t ok = 0, ng = 0, review = 0;
    for (const auto& r : results) {
        if (r.status == "OK") ++ok;
        else if (r.status == "NG") ++ng;
        else ++review;
    }
    std::ofstream out(path);
    out << "# D24 两分钟演示结果表（DEMO/FIXTURE/TEACHING）\n\n"
        << "评估范围：四个固定 ID 输入，传统阈值 + 连通域教学流程；真实 GPU、模型权重、工厂图像均为 NOT_RUN。\n\n"
        << "| ID | 类型 | 状态 | 方法 | ROI | 最大面积 | 阈值 | 总耗时(ms) | 原因 |\n|---|---|---|---|---|---:|---:|---:|---|\n";
    for (const auto& r : results) {
        out << "| " << r.input.id << " | " << r.input.kind << " | **" << r.status << "** | "
            << r.input.method << " | " << r.input.roi << " | " << r.input.max_area << " | "
            << r.input.threshold << " | " << std::fixed << std::setprecision(3) << r.elapsed_ms
            << " | " << r.reason << " |\n";
    }
    out << "\n汇总：OK=" << ok << "，NG=" << ng << "，REVIEW=" << review << "。损坏或定位失败不会显示绿色 OK。\n\n"
        << "## 120 秒演示脚本\n\n"
        << "- 0–20 秒：说明四个输入 ID、ROI 和 DEMO 标识。\n"
        << "- 20–60 秒：依次演示读图、校验、定位、阈值、连通域与状态分支。\n"
        << "- 60–90 秒：解释 broken-004 进入 REVIEW 的原因，并从 `demo_log.txt` 回溯。\n"
        << "- 90–110 秒：展示结果表和每条记录的面积、阈值、耗时。\n"
        << "- 110–120 秒：说明限制：无真实相机、GPU、权重和产线验收，后续需从另一工作目录复跑。\n\n"
        << "## 可复跑说明\n\n"
        << "程序不依赖私人绝对路径；使用 `--output` 可把三份产物写入任意干净目录。\n";
}

int main(int argc, char** argv) {
    const fs::path output = output_path(argc, argv);
    fs::create_directories(output);
    std::vector<Result> results;
    for (const auto& input : demo_inputs()) results.push_back(inspectOne(input));
    write_manifest(output / "demo_manifest.csv", results);
    write_sheet(output / "result_sheet.md", results);
    write_log(output / "demo_log.txt", results);
    std::size_t review = 0;
    for (const auto& result : results) if (result.status == "REVIEW") ++review;
    std::cout << "D24 完成：已生成 demo_manifest.csv、result_sheet.md、demo_log.txt\n";
    std::cout << "输出目录：" << output.string() << "\n";
    std::cout << "中文摘要：四个 ID 已调度；损坏/定位失败进入 REVIEW，REVIEW 数量=" << review
              << "；每条结果含方法、ROI、面积、阈值、原因和耗时。\n";
    return 0;
}
