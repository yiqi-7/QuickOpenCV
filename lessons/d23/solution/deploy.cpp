// D23 部署路线 B：独立的 C++17 阶段比较教学程序。
// 编译：g++ -std=c++17 -O2 deploy.cpp -o deploy
// 运行：./deploy [输出目录]
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <string>
#include <vector>

namespace fs = std::filesystem;
struct Difference { std::string stage; int index; float reference; float candidate; float abs_diff; };
Difference compareStages(const std::map<std::string, std::vector<float>>& ref,
                         const std::map<std::string, std::vector<float>>& got,
                         float tolerance = 1e-6f) {
    for (const auto& [stage, values] : ref) {
        auto it = got.find(stage);
        if (it == got.end()) return {stage, -1, 0, 0, INFINITY};
        if (it->second.size() != values.size()) return {stage, -2, static_cast<float>(values.size()), static_cast<float>(it->second.size()), INFINITY};
        for (std::size_t i = 0; i < values.size(); ++i) {
            const float diff = std::fabs(values[i] - it->second[i]);
            if (diff > tolerance) return {stage, static_cast<int>(i), values[i], it->second[i], diff};
        }
    }
    return {"PASS", -1, 0, 0, 0};
}
int main(int argc, char** argv) {
    fs::path out = argc > 1 ? fs::path(argv[1]) : fs::path("runs/solutions/d23/deploy");
    fs::create_directories(out);
    const std::map<std::string, std::vector<float>> reference{{"decode", {0.1f,0.2f,0.3f}}, {"resize", {0.1f,0.2f,0.3f}}, {"normalize", {-0.8f,-0.6f,-0.4f}}};
    const std::map<std::string, std::vector<float>> wrong{{"decode", {0.3f,0.2f,0.1f}}, {"resize", {0.3f,0.2f,0.1f}}, {"normalize", {-0.4f,-0.6f,-0.8f}}};
    const auto first = compareStages(reference, wrong);
    const auto fixed = compareStages(reference, reference);
    std::ofstream csv(out / "regression_cpp.csv");
    csv << "case,stage,index,reference,candidate,abs_diff\n";
    csv << "wrong_rgb_order," << first.stage << ',' << first.index << ',' << first.reference << ',' << first.candidate << ',' << first.abs_diff << '\n';
    csv << "fixed_rgb_order," << fixed.stage << ',' << fixed.index << ',' << fixed.reference << ',' << fixed.candidate << ',' << fixed.abs_diff << '\n';
    std::ofstream md(out / "diagnosis_cpp.md");
    md << "# D23 C++ 部署诊断（DEMO/FIXTURE/TEACHING）\n\n"
       << "锁定 CPU/FP32/batch1，候选仅注入 RGB/BGR 顺序错误。\n\n"
       << "首个差异：`" << first.stage << "[" << first.index << "]`，绝对差 `" << std::setprecision(8) << first.abs_diff << "`。\n\n"
       << "修复后回归：`" << fixed.stage << "`。真实模型与后端为 NOT_RUN。\n";
    std::cout << "D23 deploy.cpp 完成：首个差异在 " << first.stage << '[' << first.index << "]，已生成 diagnosis_cpp.md、regression_cpp.csv\n";
    std::cout << "中文摘要：逐阶段同坐标比较，单变量修复后回归通过。\n";
}
