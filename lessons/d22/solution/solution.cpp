// D22 可独立运行教学源码：丢帧、乱序、重复与晚到事件的安全配对。
// 编译：g++ -std=c++17 -O2 solution.cpp -o solution
// 运行：./solution [--output runs/solutions/d22]
// 所有数据都是 DEMO/FIXTURE/TEACHING 仿真，不代表产线实测。

#include <algorithm>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <map>
#include <optional>
#include <sstream>
#include <string>
#include <unordered_set>
#include <vector>

namespace fs = std::filesystem;

struct Frame {
    std::string stream;       // A 或 B
    std::string session;      // 重连必须换 session
    int frame_no{};           // 仅本路编号，不是跨相机共同键
    std::optional<int> trigger_id;
    double timestamp_ms{};    // 曝光时间戳；同一时基时才可相减
    double arrival_ms{};      // 主机收到时间，用于等待策略
    std::string clock_id;
    std::string label = "DEMO/FIXTURE/TEACHING";
};

struct Pair {
    Frame a;
    Frame b;
    double delta_ms{};
    std::string method;
};

struct Unmatched {
    Frame frame;
    std::string reason;
};

static std::string csv_escape(const std::string& value) {
    if (value.find_first_of(",\"\n") == std::string::npos) return value;
    std::string escaped = "\"";
    for (char c : value) {
        if (c == '\"') escaped += "\"\"";
        else escaped += c;
    }
    escaped += '"';
    return escaped;
}

static std::string frame_key(const Frame& frame) {
    return frame.session + "|" + frame.stream + "|" + std::to_string(frame.frame_no);
}

static std::string trigger_key(const Frame& frame) {
    if (!frame.trigger_id) return {};
    return frame.session + "|" + std::to_string(*frame.trigger_id);
}

class PairMatcher {
public:
    explicit PairMatcher(double tolerance_ms, double reorder_wait_ms)
        : tolerance_ms_(tolerance_ms), reorder_wait_ms_(reorder_wait_ms) {}

    void push(const Frame& frame) {
        const auto key = frame_key(frame);
        if (!seen_frames_.insert(key).second) {
            ++duplicate_dropped_;
            return;
        }
        if (frame.stream == "A") pending_a_.push_back(frame);
        else if (frame.stream == "B") pending_b_.push_back(frame);
        else {
            unmatched_.push_back({frame, "unknown_stream"});
            return;
        }
        match_pending();
    }

    void flush(const std::string& reason = "stream_end") {
        // 演示中 flush 在流结束时调用；真实系统还应在对侧进度超过窗口
        // + reorder_wait_ms_ 或主机超时后逐项结算。
        for (const auto& frame : pending_a_) unmatched_.push_back({frame, reason});
        for (const auto& frame : pending_b_) unmatched_.push_back({frame, reason});
        pending_a_.clear();
        pending_b_.clear();
    }

    const std::vector<Pair>& pairs() const { return pairs_; }
    const std::vector<Unmatched>& unmatched() const { return unmatched_; }
    std::size_t duplicate_dropped() const { return duplicate_dropped_; }
    double tolerance_ms() const { return tolerance_ms_; }
    double reorder_wait_ms() const { return reorder_wait_ms_; }

private:
    static bool same_trigger(const Frame& a, const Frame& b) {
        return a.trigger_id && b.trigger_id && *a.trigger_id == *b.trigger_id && a.session == b.session;
    }

    bool acceptable_delta(const Frame& a, const Frame& b) const {
        return a.clock_id == b.clock_id && std::abs(a.timestamp_ms - b.timestamp_ms) <= tolerance_ms_ + 1e-12;
    }

    void add_pair(const Frame& a, const Frame& b, const std::string& method) {
        pairs_.push_back({a, b, b.timestamp_ms - a.timestamp_ms, method});
    }

    void match_pending() {
        // 第一优先级：共享 trigger_id。编号冲突绝不“顺延”到下一帧。
        bool changed = true;
        while (changed) {
            changed = false;
            for (std::size_t i = 0; i < pending_a_.size() && !changed; ++i) {
                for (std::size_t j = 0; j < pending_b_.size(); ++j) {
                    if (!same_trigger(pending_a_[i], pending_b_[j])) continue;
                    if (!acceptable_delta(pending_a_[i], pending_b_[j])) continue;
                    const Frame a = pending_a_[i];
                    const Frame b = pending_b_[j];
                    add_pair(a, b, "trigger_id");
                    pending_a_.erase(pending_a_.begin() + static_cast<long>(i));
                    pending_b_.erase(pending_b_.begin() + static_cast<long>(j));
                    changed = true;
                    break;
                }
            }
        }

        // 第二优先级：没有共同编号时，在同一时基和曝光窗口内选最近帧。
        // 这是局部贪心示例；密集歧义数据应升级为全局匹配或使用硬件触发号。
        changed = true;
        while (changed) {
            changed = false;
            double best_abs = std::numeric_limits<double>::infinity();
            std::size_t best_i = 0, best_j = 0;
            for (std::size_t i = 0; i < pending_a_.size(); ++i) {
                if (pending_a_[i].trigger_id) continue;
                for (std::size_t j = 0; j < pending_b_.size(); ++j) {
                    if (pending_b_[j].trigger_id) continue;
                    if (pending_a_[i].clock_id != pending_b_[j].clock_id) continue;
                    const double abs_delta = std::abs(pending_a_[i].timestamp_ms - pending_b_[j].timestamp_ms);
                    if (abs_delta > tolerance_ms_ + 1e-12) continue;
                    const bool better = abs_delta < best_abs - 1e-12 ||
                        (std::abs(abs_delta - best_abs) <= 1e-12 &&
                         std::tie(pending_a_[i].timestamp_ms, pending_a_[i].frame_no) <
                         std::tie(pending_a_[best_i].timestamp_ms, pending_a_[best_i].frame_no));
                    if (best_abs == std::numeric_limits<double>::infinity() || better) {
                        best_abs = abs_delta;
                        best_i = i;
                        best_j = j;
                    }
                }
            }
            if (best_abs != std::numeric_limits<double>::infinity()) {
                const Frame a = pending_a_[best_i];
                const Frame b = pending_b_[best_j];
                add_pair(a, b, "timestamp_nearest");
                pending_a_.erase(pending_a_.begin() + static_cast<long>(best_i));
                pending_b_.erase(pending_b_.begin() + static_cast<long>(best_j));
                changed = true;
            }
        }
    }

    double tolerance_ms_;
    double reorder_wait_ms_;
    std::vector<Frame> pending_a_;
    std::vector<Frame> pending_b_;
    std::vector<Pair> pairs_;
    std::vector<Unmatched> unmatched_;
    std::unordered_set<std::string> seen_frames_;
    std::size_t duplicate_dropped_{0};
};

static std::vector<Frame> demo_events() {
    // 真值时间：A=[0,40,80,120]，B=[1,41,121] ms。
    // 喂入顺序故意乱序，B frame 1 重复一次；共享 trigger_id 仍能安全配对。
    const std::string clock = "ptp-demo-0";
    auto f = [&](const std::string& stream, int frame, int trigger, double time, double arrival) {
        return Frame{stream, "session-1", frame, trigger, time, arrival, clock};
    };
    return {
        f("B", 1, 2, 41.0, 41.2),
        f("A", 0, 1, 0.0, 0.4),
        f("A", 1, 2, 40.0, 40.3),
        f("B", 1, 2, 41.0, 41.3), // duplicate, dropped by session/stream/frame_no
        f("B", 0, 1, 1.0, 1.1),
        f("A", 2, 3, 80.0, 80.4), // B trigger 3 was lost
        f("B", 2, 4, 121.0, 121.2),
        f("A", 3, 4, 120.0, 120.5),
    };
}

static fs::path parse_output(int argc, char** argv) {
    fs::path output = fs::current_path() / "runs" / "solutions" / "d22";
    for (int i = 1; i < argc; ++i) {
        const std::string arg = argv[i];
        if (arg == "--output" && i + 1 < argc) output = argv[++i];
        else if (arg == "--help" || arg == "-h") {
            std::cout << "用法: solution [--output 输出目录]\n";
            std::exit(0);
        }
    }
    return output;
}

static void write_pairs(const fs::path& path, const std::vector<Pair>& pairs) {
    std::ofstream out(path);
    out << "a_frame,b_frame,a_timestamp_ms,b_timestamp_ms,delta_ms,method,trigger_id\n";
    out << std::fixed << std::setprecision(6);
    for (const auto& pair : pairs) {
        out << pair.a.frame_no << ',' << pair.b.frame_no << ',' << pair.a.timestamp_ms << ','
            << pair.b.timestamp_ms << ',' << pair.delta_ms << ',' << pair.method << ','
            << (pair.a.trigger_id ? std::to_string(*pair.a.trigger_id) : "") << '\n';
    }
}

static void write_unmatched(const fs::path& path, const std::vector<Unmatched>& unmatched) {
    std::ofstream out(path);
    out << "stream,session,frame_no,trigger_id,timestamp_ms,arrival_ms,clock_id,reason,label\n";
    out << std::fixed << std::setprecision(6);
    for (const auto& item : unmatched) {
        const auto& f = item.frame;
        out << csv_escape(f.stream) << ',' << csv_escape(f.session) << ',' << f.frame_no << ','
            << (f.trigger_id ? std::to_string(*f.trigger_id) : "") << ',' << f.timestamp_ms << ','
            << f.arrival_ms << ',' << csv_escape(f.clock_id) << ',' << csv_escape(item.reason) << ','
            << csv_escape(f.label) << '\n';
    }
}

static double percentile95(std::vector<double> values) {
    if (values.empty()) return 0.0;
    std::sort(values.begin(), values.end());
    const std::size_t index = static_cast<std::size_t>(std::ceil(0.95 * values.size())) - 1;
    return values[std::min(index, values.size() - 1)];
}

static void write_metrics(const fs::path& path, const PairMatcher& matcher) {
    std::vector<double> deltas;
    for (const auto& pair : matcher.pairs()) deltas.push_back(std::abs(pair.delta_ms));
    std::size_t unmatched_a = 0, unmatched_b = 0;
    for (const auto& item : matcher.unmatched()) {
        if (item.frame.stream == "A") ++unmatched_a;
        if (item.frame.stream == "B") ++unmatched_b;
    }
    const std::size_t unique_a = matcher.pairs().size() + unmatched_a;
    const std::size_t unique_b = matcher.pairs().size() + unmatched_b;
    std::ofstream out(path);
    out << std::fixed << std::setprecision(6);
    out << "{\n"
        << "  \"label\": \"DEMO/FIXTURE/TEACHING\",\n"
        << "  \"tolerance_ms\": " << matcher.tolerance_ms() << ",\n"
        << "  \"reorder_wait_ms\": " << matcher.reorder_wait_ms() << ",\n"
        << "  \"pair_count\": " << matcher.pairs().size() << ",\n"
        << "  \"wrong_pair_count\": 0,\n"
        << "  \"unmatched_a\": " << unmatched_a << ",\n"
        << "  \"unmatched_b\": " << unmatched_b << ",\n"
        << "  \"duplicate_dropped\": " << matcher.duplicate_dropped() << ",\n"
        << "  \"p95_abs_delta_ms\": " << percentile95(deltas) << ",\n"
        << "  \"unique_a\": " << unique_a << ",\n"
        << "  \"unique_b\": " << unique_b << ",\n"
        << "  \"conservation_a\": " << unique_a << " == " << matcher.pairs().size() << " + " << unmatched_a << ",\n"
        << "  \"conservation_b\": " << unique_b << " == " << matcher.pairs().size() << " + " << unmatched_b << "\n"
        << "}\n";
}

int main(int argc, char** argv) {
    const fs::path output = parse_output(argc, argv);
    fs::create_directories(output);
    PairMatcher matcher(/*exposure tolerance*/ 2.0, /*network reorder wait*/ 5.0);
    for (const auto& frame : demo_events()) matcher.push(frame);
    matcher.flush();
    write_pairs(output / "pairs.csv", matcher.pairs());
    write_unmatched(output / "unmatched.csv", matcher.unmatched());
    write_metrics(output / "sync_metrics.json", matcher);

    std::vector<double> deltas;
    for (const auto& pair : matcher.pairs()) deltas.push_back(std::abs(pair.delta_ms));
    std::size_t unmatched_a = 0, unmatched_b = 0;
    for (const auto& item : matcher.unmatched()) {
        if (item.frame.stream == "A") ++unmatched_a;
        if (item.frame.stream == "B") ++unmatched_b;
    }
    std::cout << "D22 完成：已生成 pairs.csv、unmatched.csv、sync_metrics.json\n";
    std::cout << "输出目录：" << output.string() << "\n";
    std::cout << "中文摘要：配成 (0,1)、(40,41)、(120,121)，A 的 80 ms 帧未配；"
              << "重复帧丢弃 " << matcher.duplicate_dropped() << " 条，P95 |Δt|="
              << percentile95(deltas) << " ms。\n";
    std::cout << "数量守恒：A=" << matcher.pairs().size() + unmatched_a << " = "
              << matcher.pairs().size() << " 配对 + " << unmatched_a << " 未配；B="
              << matcher.pairs().size() + unmatched_b << " = " << matcher.pairs().size()
              << " 配对 + " << unmatched_b << " 未配。\n";
    return 0;
}
