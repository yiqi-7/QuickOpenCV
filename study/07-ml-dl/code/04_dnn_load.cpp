// ============================================================================
// 练习 37：加载模型：
// 对应教程：study/07-ml-dl/教程原文.md
// 建议文件名：study/07-ml-dl/code/04_dnn_load.cpp
//
// 本课要练的 OpenCV API
//   见教程原文中的代码块
//
// 动手步骤
//   1. 按教程原文里的代码块自己敲一遍实现（不要复制粘贴，先写后对照）
//   2. 需要素材时用 study/07-ml-dl/assets/ 下的文件（路径要写全，从仓库根目录算起）
//   3. 运行：.\build.ps1 07_ml_dl_04_dnn_load -Run
//   4. 结果文件统一写回仓库根目录的 output/ 目录
//
// 验收
//   程序能编译运行，且 加载模型： 的效果能在窗口里看到
// ============================================================================

#include <opencv2/opencv.hpp>
#include <opencv2/dnn.hpp>
#include <iostream>

using namespace cv;
using namespace std;

int main()
{
    // 加载预训练的ONNX模型 
    cv::dnn::Net net = cv::dnn::readNetFromONNX("study/07-ml-dl/assets/tiny_classifier.onnx");

    if (net.empty()) {
        std::cerr << "加载模型失败" << std::endl;
        return -1;
    }

    std::cout << "模型加载成功" << std::endl; 

    std::vector<std::string> outNames = net.getUnconnectedOutLayersNames(); 
    std::cout << "输出层数量" << outNames.size() << std::endl;

    for (auto s : outNames) {
        std::cout << s << std::endl; 
    }

    return 0;
}
