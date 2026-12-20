// D15 完整教学源码：ROI 选型和分数图接入
#include <opencv2/imgproc.hpp>
#include <opencv2/imgcodecs.hpp>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <vector>

namespace fs = std::filesystem;
struct Candidate { std::string method; double iou; double time_ms; std::string status; };
int main() {
    const fs::path out = fs::path("runs") / "solutions" / "d15"; fs::create_directories(out);
    std::vector<Candidate> candidates{{"fixed_roi",0.92,0.12,"SUCCESS"},{"edge",0.88,1.42,"SUCCESS"},{"template",0.90,2.31,"SUCCESS"},{"SIFT",0.0,4.90,"ROI_FAIL"}};
    std::ofstream csv(out / "roi_comparison.csv"); csv << "method,iou,time_ms,status\n";
    for (const auto& c : candidates) csv << c.method << ',' << c.iou << ',' << c.time_ms << ',' << c.status << '\n';
    cv::Mat score(240,320,CV_32FC1,cv::Scalar(0)); cv::rectangle(score,{80,50,160,130},cv::Scalar(0.82f),-1);
    cv::Mat visible; score.convertTo(visible,CV_8UC1,255.0); cv::imwrite((out / "demo_score.png").string(),visible);
    std::ofstream policy(out / "roi_policy.json"); policy << "{\n  \"selected\": \"fixed_roi\",\n  \"model_source\": \"DEMO_SCORE\",\n  \"failed_roi\": \"REVIEW\",\n  \"score_type\": \"float32\"\n}\n";
    std::ofstream md(out / "roi_report.md"); md << "# D15 定位接入\n\n固定 ROI 在当前稳定相机 fixture 上优先；失效定位不得继续判 OK，必须 REVIEW。分数图保留浮点值，DEMO_SCORE 不代表 DCPNet。\n";
    std::cout << "D15 完整示例运行完成\n选用: fixed_roi\n分数来源: DEMO_SCORE\n输出: " << out << "\n";
    return 0;
}
