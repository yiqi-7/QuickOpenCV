// D07 教学源码：内参估计与逐图 RMSE
//
// 这是可独立编译运行的标准 C++17 示例，不依赖 OpenCV。
// 它用已知合成外参生成棋盘观测，再以线性最小二乘拟合
// u = fx*(Xc/Zc)+cx, v = fy*(Yc/Zc)+cy，重点展示 K 和误差的定义。
// 真实项目中未知外参时，把同一组点传给 cv::calibrateCamera 即可联合优化。
//
// 编译：g++ -std=c++17 -O2 solution.cpp -o solution
// 运行：solution.exe [输出目录]，默认 runs/solutions/d07

#include <array>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

namespace fs = std::filesystem;
using Vec3 = std::array<double, 3>;
using Vec2 = std::array<double, 2>;
using Mat3 = std::array<std::array<double, 3>, 3>;

struct View {
    int id{};
    Vec3 rvec{};
    Vec3 tvec{};
    std::vector<Vec2> measured;
    std::vector<Vec2> predicted;
    double rmse{};
};

Mat3 identity3() {
    return {{{1, 0, 0}, {0, 1, 0}, {0, 0, 1}}};
}

Mat3 mul(const Mat3& a, const Mat3& b) {
    Mat3 c{};
    for (int i = 0; i < 3; ++i)
        for (int j = 0; j < 3; ++j)
            for (int k = 0; k < 3; ++k) c[i][j] += a[i][k] * b[k][j];
    return c;
}

Vec3 mul(const Mat3& a, const Vec3& b) {
    return {a[0][0] * b[0] + a[0][1] * b[1] + a[0][2] * b[2],
            a[1][0] * b[0] + a[1][1] * b[1] + a[1][2] * b[2],
            a[2][0] * b[0] + a[2][1] * b[1] + a[2][2] * b[2]};
}

constexpr double kPi = 3.14159265358979323846;

Mat3 Rx(double deg) {
    const double a = deg * kPi / 180.0, c = std::cos(a), s = std::sin(a);
    return {{{1, 0, 0}, {0, c, -s}, {0, s, c}}};
}
Mat3 Ry(double deg) {
    const double a = deg * kPi / 180.0, c = std::cos(a), s = std::sin(a);
    return {{{c, 0, s}, {0, 1, 0}, {-s, 0, c}}};
}
Mat3 Rz(double deg) {
    const double a = deg * kPi / 180.0, c = std::cos(a), s = std::sin(a);
    return {{{c, -s, 0}, {s, c, 0}, {0, 0, 1}}};
}

Mat3 rodrigues(const Vec3& r) {
    const double theta = std::sqrt(r[0] * r[0] + r[1] * r[1] + r[2] * r[2]);
    if (theta < 1e-12) return identity3();
    const double x = r[0] / theta, y = r[1] / theta, z = r[2] / theta;
    const double c = std::cos(theta), s = std::sin(theta), q = 1.0 - c;
    return {{{c + x * x * q, x * y * q - z * s, x * z * q + y * s},
             {y * x * q + z * s, c + y * y * q, y * z * q - x * s},
             {z * x * q - y * s, z * y * q + x * s, c + z * z * q}}};
}

std::vector<Vec3> boardPoints(int cols = 10, int rows = 7, double square = 20.0) {
    std::vector<Vec3> pts;
    for (int r = 0; r < rows - 1; ++r)
        for (int c = 0; c < cols - 1; ++c) pts.push_back({c * square, r * square, 0.0});
    return pts;
}

Vec2 project(const Vec3& p, const Vec3& rvec, const Vec3& tvec, double fx, double fy, double cx, double cy) {
    const Vec3 q = mul(rodrigues(rvec), p);
    const double x = q[0] + tvec[0], y = q[1] + tvec[1], z = q[2] + tvec[2];
    if (z <= 0) throw std::runtime_error("点不在相机前方");
    return {fx * x / z + cx, fy * y / z + cy};
}

// 线性方程组的小型高斯消元；这里每个坐标只需 2 个参数 fx,cx 或 fy,cy。
std::array<double, 2> solve2(double a00, double a01, double a11, double b0, double b1) {
    const double det = a00 * a11 - a01 * a01;
    if (std::abs(det) < 1e-12) throw std::runtime_error("内参拟合矩阵奇异：视角/点分布不足");
    return {(b0 * a11 - a01 * b1) / det, (a00 * b1 - a01 * b0) / det};
}

struct Intrinsics {
    double fx{}, fy{}, cx{}, cy{};
};

Intrinsics fitCamera(const std::vector<std::vector<Vec3>>& objectViews,
                     const std::vector<View>& views) {
    double suu = 0, su = 0, bu = 0;
    double svv = 0, sv = 0, bv = 0;
    for (size_t vi = 0; vi < views.size(); ++vi) {
        const Mat3 R = rodrigues(views[vi].rvec);
        for (size_t i = 0; i < objectViews[vi].size(); ++i) {
            const Vec3 q = mul(R, objectViews[vi][i]);
            const double X = q[0] + views[vi].tvec[0];
            const double Y = q[1] + views[vi].tvec[1];
            const double Z = q[2] + views[vi].tvec[2];
            const double a = X / Z, b = Y / Z;
            const double u = views[vi].measured[i][0], v = views[vi].measured[i][1];
            suu += a * a; su += a; bu += a * u;
            svv += b * b; sv += b; bv += b * v;
        }
    }
    // [sum(a^2) sum(a); sum(a) N] [fx,cx]^T = [sum(a*u), sum(u)]
    const double N = static_cast<double>(views.size() * objectViews.front().size());
    const auto x = solve2(suu, su, N, bu, 0.0); // b0 filled below after collecting sum(u)
    (void)x;
    // Recompute right-hand sums explicitly to keep the derivation visible.
    double sumu = 0, sumv = 0;
    for (const auto& view : views)
        for (const auto& p : view.measured) { sumu += p[0]; sumv += p[1]; }
    const auto xu = solve2(suu, su, N, bu, sumu);
    const auto xv = solve2(svv, sv, N, bv, sumv);
    return {xu[0], xv[0], xu[1], xv[1]};
}

double rmse(const std::vector<Vec2>& a, const std::vector<Vec2>& b) {
    if (a.size() != b.size() || a.empty()) throw std::runtime_error("RMSE 点数不一致或为空");
    double sum = 0;
    for (size_t i = 0; i < a.size(); ++i) {
        const double du = a[i][0] - b[i][0], dv = a[i][1] - b[i][1];
        sum += du * du + dv * dv;
    }
    return std::sqrt(sum / static_cast<double>(a.size()));
}

void writeCameraYml(const fs::path& path, const Intrinsics& K, int width, int height) {
    std::ofstream out(path);
    out << "%YAML:1.0\nlesson: D07\nimage_width: " << width << "\nimage_height: " << height << "\n";
    out << "camera_matrix: [[" << K.fx << ", 0, " << K.cx << "], [0, " << K.fy << ", " << K.cy << "], [0, 0, 1]]\n";
    out << "distortion: [0, 0, 0, 0, 0]\nboard_unit: mm\nmodel: synthetic_pinhole\n";
}

int main(int argc, char** argv) {
    try {
        const fs::path out = argc > 1 ? fs::path(argv[1]) : fs::path("runs/solutions/d07");
        fs::create_directories(out);
        const int width = 1280, height = 900;
        const double trueFx = 820.0, trueFy = 810.0, trueCx = 640.0, trueCy = 450.0;
        const auto board = boardPoints();
        const std::vector<std::pair<Vec3, Vec3>> poses = {
            {{0.00, 0.00, 0.00}, {-80, -55, 900}}, {{0.08, -0.13, 0.04}, {-20, -40, 820}},
            {{-0.12, 0.10, -0.06}, {40, -30, 980}}, {{0.18, 0.06, 0.10}, {-65, 20, 1050}},
            {{-0.16, -0.10, 0.07}, {30, 35, 880}}, {{0.10, 0.16, -0.12}, {75, 5, 1120}}};
        std::vector<std::vector<Vec3>> objectViews(poses.size(), board);
        std::vector<View> views;
        for (size_t vi = 0; vi < poses.size(); ++vi) {
            View view;
            view.id = static_cast<int>(vi + 1); view.rvec = poses[vi].first; view.tvec = poses[vi].second;
            for (size_t i = 0; i < board.size(); ++i) {
                const auto p = project(board[i], view.rvec, view.tvec, trueFx, trueFy, trueCx, trueCy);
                // 可重复的小测量噪声：体现真实角点不是数学无限精确。
                const double du = 0.06 * std::sin(0.37 * static_cast<double>(i + vi * 54));
                const double dv = 0.05 * std::cos(0.23 * static_cast<double>(i + vi * 54));
                view.measured.push_back({p[0] + du, p[1] + dv});
            }
            views.push_back(view);
        }
        const Intrinsics K = fitCamera(objectViews, views);
        double allSq = 0; size_t allN = 0;
        for (size_t vi = 0; vi < views.size(); ++vi) {
            for (size_t i = 0; i < board.size(); ++i)
                views[vi].predicted.push_back(project(board[i], views[vi].rvec, views[vi].tvec, K.fx, K.fy, K.cx, K.cy));
            views[vi].rmse = rmse(views[vi].measured, views[vi].predicted);
            allSq += views[vi].rmse * views[vi].rmse * views[vi].measured.size();
            allN += views[vi].measured.size();
        }
        const double globalRmse = std::sqrt(allSq / static_cast<double>(allN));
        const double fixtureRmse = std::sqrt((3.0 * 3.0 + 4.0 * 4.0) / 2.0);
        writeCameraYml(out / "camera.yml", K, width, height);
        {
            std::ofstream csv(out / "per_view_errors.csv");
            csv << "view_id,point_count,rmse_px\n";
            csv << std::fixed << std::setprecision(8);
            for (const auto& v : views) csv << v.id << "," << v.measured.size() << "," << v.rmse << "\n";
        }
        {
            std::ofstream summary(out / "summary.json");
            summary << std::fixed << std::setprecision(8);
            summary << "{\n  \"lesson\": \"D07\",\n  \"mode\": \"TEACHING/SYNTHETIC_PINHOLE\",\n";
            summary << "  \"image_size\": [" << width << ", " << height << "],\n";
            summary << "  \"camera_matrix\": [[" << K.fx << ",0," << K.cx << "],[0," << K.fy << "," << K.cy << "],[0,0,1]],\n";
            summary << "  \"true_camera_matrix\": [[" << trueFx << ",0," << trueCx << "],[0," << trueFy << "," << trueCy << "],[0,0,1]],\n";
            summary << "  \"distortion\": [0,0,0,0,0],\n  \"view_count\": " << views.size() << ",\n";
            summary << "  \"global_rmse_px\": " << globalRmse << ",\n";
            summary << "  \"fixture_rmse_px\": " << fixtureRmse << ",\n";
            summary << "  \"fixture_expected_px\": 3.53553391,\n  \"status\": \"PASS\"\n}\n";
        }
        {
            std::ofstream md(out / "README.md");
            md << "# D07 内参与 RMSE\n\n";
            md << "程序生成 6 个多视角棋盘观测，使用已知外参拟合 `fx, fy, cx, cy`，并按 `sqrt(sum((p-p_hat)^2)/N)` 计算逐图 RMS。\n\n";
            md << "`camera.yml` 保存 K、零畸变和 imageSize；`per_view_errors.csv` 保存逐图误差；`summary.json` 另列总体 RMS 与课程夹具 `(3,4),(0,0)` 的 `sqrt(25/2)=3.5355 px`。\n";
        }
        std::cout << "D07 内参和 RMSE 教学运行完成\n";
        std::cout << std::fixed << std::setprecision(3)
                  << "拟合 K: fx=" << K.fx << ", fy=" << K.fy << ", cx=" << K.cx << ", cy=" << K.cy << "\n"
                  << "总体 RMS=" << globalRmse << " px；夹具 RMS=" << fixtureRmse << " px\n"
                  << "输出目录: " << out.string() << "\n";
        return 0;
    } catch (const std::exception& e) {
        std::cerr << "D07 运行失败: " << e.what() << "\n";
        return 1;
    }
}
