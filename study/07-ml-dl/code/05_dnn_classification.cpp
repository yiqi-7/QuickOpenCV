// ============================================================================
// 练习 38：图像分类：
// 对应教程：study/07-ml-dl/教程原文.md
// 建议文件名：study/07-ml-dl/code/05_dnn_classification.cpp
//
// 本课要练的 OpenCV API
//   见教程原文中的代码块
//
// 动手步骤
//   1. 按教程原文里的代码块自己敲一遍实现（不要复制粘贴，先写后对照）
//   2. 需要素材时用 study/07-ml-dl/assets/ 下的文件（路径要写全，从仓库根目录算起）
//   3. 运行：.\build.ps1 07_ml_dl_05_dnn_classification -Run
//   4. 结果文件统一写回仓库根目录的 output/ 目录
//
// 验收
//   程序能编译运行，且 图像分类： 的效果能在窗口里看到
// ============================================================================

#include <opencv2/opencv.hpp>
#include <opencv2/dnn.hpp>
#include <iostream>
#include <fstream>
#include <vector>
#include <algorithm>
#include <numeric>

using namespace cv;
using namespace std;

int main()
{
    cv::dnn::Net net = cv::dnn::readNetFromONNX("study/07-ml-dl/assets/mobilenetv2-7.onnx");
    if (net.empty()) {
        std::cerr << "加载模型错误" << std::endl;
        return -1;
    }

    // 加载图片 
    cv::Mat image = cv::imread("study/07-ml-dl/assets/image.jpg");
    if (image.empty()) {
        std::cerr << "加载图片错误" << std::endl;
        return -1;
    }

    // 预处理图像： ImageNet标准归一化（x/255 - mea） / std 
    // blobFromImage的计算是(img - mean) * scale, 因此scale = 1/(255*std), mean = 均值/std

    const double std_val = 0.226;
    // blob 就是为了得到张量[1, 3, 224, 224], 由此就可以输入到神经网络中
    cv::Mat blob = cv::dnn::blobFromImage(
        image, 
        1.0 / (255.0 * std_val), // 缩放系数
        cv::Size(224, 224),
        cv::Scalar(0.485 / std_val, 0.456 / std_val, 0.406 / std_val), //各通道需要减去的均值
        true, // BGR 转 RGB
        false
    );

    net.setInput(blob);
    cv::Mat prob = net.forward(); // 输出 1x1000

    // 转化成概率, 需要softmax
    std::vector<float> scores(prob.ptr<float>(0), prob.ptr<float>(0) + prob.size[1]);
    float mx = *std::max_element(scores.begin(), scores.end());
    float sum = 0.0f;
    for (float& v : scores) { v = std::exp(v - mx); sum += v; }
    for (float& v : scores) v /= sum; 

    // 取top5
    std::vector<int> idx(scores.size());
    std::iota(idx.begin(), idx.end(), 0);
    std::partial_sort(idx.begin(), idx.begin() + 5, idx.end(), [&](int a, int b) {
        return scores[a] > scores[b];
    });

    // 读取类别 
    std::vector<std::string> labels;
    std::ifstream in("study/07-ml-dl/assets/imagenet_classes.txt");
    std::string line; 
    while (std::getline(in, line)) {
        if (!line.empty() && line.back() == '\r') line.pop_back();
        if (!line.empty()) labels.push_back(line);
    }

    // 打印结果 
    for (int k = 0; k < 5; ++k) {
        int i = idx[k];
        std::string name = (i < (int)labels.size() ? labels[i] : ("class_" + std::to_string(i)));

        printf("%-24s %.2f%%\n", name.c_str(), scores[i] * 100.0f);
    }

    return 0;
}
