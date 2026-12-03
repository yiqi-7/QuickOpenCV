// ============================================================================
// 练习 16：**主要功能**
// 对应教程：study/03-basic-modules/教程原文.md
// 建议文件名：study/03-basic-modules/code/06_dnn.cpp
//
// 本课要练的 OpenCV API
//   readNetFromONNX、blobFromImage、Net::setInput、Net::forward
//
// 可直接用的模型（都在 study/03-basic-modules/assets/ 下）
//   mobilenetv2-7.onnx        13.6 MB，输入 224x224，输出 1000 类，需要自己做 softmax
//   imagenet_classes.txt      1000 个类别名称，按行对应输出索引
//   squeezenet1.0-8.onnx      4.7 MB，输入 224x224，末尾自带 softmax
//   tiny_classifier.onnx      73 KB 随机权重，只能验证流程跑通
//
// 动手步骤
//   1. 按教程原文里的代码块自己敲一遍实现（不要复制粘贴，先写后对照）
//      DNN 这一节教程原文里有完整可运行的版本，预期结果是把 test.jpg 识别为 lemon
//   2. 需要素材时用 study/03-basic-modules/assets/ 下的文件（路径要写全，从仓库根目录算起）
//   3. 运行：.\build.ps1 06_dnn -Run
//   4. 结果文件统一写回仓库根目录的 output/ 目录
//
// 验收
//   程序能编译运行，并打印出 test.jpg 的 top5 分类结果（第一位应是 lemon）
// ============================================================================

#include <opencv2/opencv.hpp>
#include <opencv2/dnn.hpp>
#include <iostream>
#include <fstream>
#include <vector>
#include <algorithm>
#include <numeric>

using namespace cv;
using namespace dnn;
using namespace std;

int main()
{
    // 1.读取模型和图像
    Net net = readNetFromONNX("study/03-basic-modules/assets/mobilenetv2-7.onnx");
    if (net.empty()) {
        cout << "模型加载失败" << endl;
        return -1;
    }

    Mat image = imread("study/03-basic-modules/assets/test.jpg");
    if (image.empty()) {
        cout << "读取图像失败" << endl;
        return -1;
    }

    // 2.预处理：切换格式
    /*
    blobFromImage 计算方式是 (img - mean) * scale 
    (x/255 - mean) / std, std取0.226
    scale = 1/(255.0*0.226) mean = 均值/std
    */
   const double std_val = 0.226;
   Mat blob = blobFromImage(image, 1.0 / (255.0 * std_val),
    Size(224, 224), Scalar(0.485 / std_val, 0.456 / std_val, 0.406 / std_val), true, // swapRG: opencv是BGR需要交换成为RGB
     false); // crop保持默认

    net.setInput(blob); 

    // 3.推理
    Mat output = net.forward(); //输出 1x1000

    // 4.去除分数做softmax
    vector<float> probs(output.ptr<float>(0), output.ptr<float>(0) + output.size[1]);
    float mx = *max_element(probs.begin(), probs.end());
    float sum = 0.0f;
    for (float& v : probs) {
        v = expf(v - mx); 
        sum += v;
    }
    for (float& v : probs) v /= sum;

    // 5.取top5
    vector<int> idx(probs.size());
    iota(idx.begin(), idx.end(), 0); 
    // 从idx.begin() 到 idx.begin()+5，前5小的放到最前面5个位置，后面的不管，这里lambda表示排序的是大的在前，所以是前五个大的
    partial_sort(idx.begin(), idx.begin() + 5, idx.end(), [&](int a, int b) {
        return probs[a] > probs[b];
    });

    // 6. 读取类别名称
    vector<string> labels; 
    ifstream in("study/03-basic-modules/assets/imagenet_classes.txt");
    string line;
    while (getline(in, line)) {
        if (!line.empty() && line.back() == '\r') 
            line.pop_back();
        if (!line.empty()) labels.push_back(line);
    }


    // 7.输出结果
    for (int k = 0; k < 5; ++k) {
        int i = idx[k];
        string name = (i < (int)labels.size()) ? labels[i] : ("class_" + to_string(i));
        printf("%-24s %.2f%%\n", name.c_str(), probs[i] * 100.0f);
    }

    return 0;
}
