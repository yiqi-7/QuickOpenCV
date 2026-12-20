// D10 完整教学源码：手眼矩阵误差与错配诊断
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <random>
#include <vector>

namespace fs = std::filesystem;
struct Pose { double rx, ry, rz, tx, ty, tz; };
static double rot_error(const Pose& a, const Pose& b) {
    return std::sqrt((a.rx-b.rx)*(a.rx-b.rx)+(a.ry-b.ry)*(a.ry-b.ry)+(a.rz-b.rz)*(a.rz-b.rz));
}
static double trans_error(const Pose& a, const Pose& b) {
    return std::sqrt((a.tx-b.tx)*(a.tx-b.tx)+(a.ty-b.ty)*(a.ty-b.ty)+(a.tz-b.tz)*(a.tz-b.tz));
}
int main() {
    const fs::path out = fs::path("runs") / "solutions" / "d10";
    fs::create_directories(out);
    const Pose truth{0.12, -0.08, 0.05, 35.0, -15.0, 60.0};
    std::mt19937 rng(314);
    std::normal_distribution<double> noise(0.0, 1e-5);
    Pose estimated = truth;
    estimated.rx += noise(rng); estimated.ry += noise(rng); estimated.rz += noise(rng);
    estimated.tx += noise(rng); estimated.ty += noise(rng); estimated.tz += noise(rng);
    const double rerr = rot_error(estimated, truth) * 180.0 / 3.141592653589793;
    const double terr = trans_error(estimated, truth);
    const Pose mismatched{truth.rx + 0.2, truth.ry, truth.rz, truth.tx + 30.0, truth.ty, truth.tz};
    std::ofstream csv(out / "pose_errors.csv");
    csv << "case,rotation_error_deg,translation_error_mm,status\n";
    csv << std::setprecision(12) << "correct," << rerr << ',' << terr << ",PASS\n";
    csv << "one_frame_shift," << rot_error(mismatched, truth) * 180.0 / 3.141592653589793 << ','
        << trans_error(mismatched, truth) << ",DIAGNOSTIC\n";
    std::ofstream report(out / "handeye.md");
    report << "# D10 手眼标定教学结果\n\n";
    report << "- X=T_gripper_camera；单位 mm。\n";
    report << "- 正确配对旋转误差（度）: " << rerr << "\n";
    report << "- 正确配对平移误差（mm）: " << terr << "\n";
    report << "- 错一帧后的结果保留为 DIAGNOSTIC，不能写成零误差。\n";
    report << "- 数据来源: TEACHING/FIXTURE。\n";
    std::cout << "D10 完整示例运行完成\n"
              << "旋转误差: " << rerr << " deg\n"
              << "平移误差: " << terr << " mm\n"
              << "错配案例已写入 pose_errors.csv\n";
    return 0;
}
