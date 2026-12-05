// ============================================================================
// 练习 35：OpenCV中的SVM：
// 对应教程：study/07-ml-dl/教程原文.md
// 建议文件名：study/07-ml-dl/code/02_svm.cpp
//
// 本课要练的 OpenCV API
//   setKernel、setType、setC
//
// 动手步骤
//   1. 按教程原文里的代码块自己敲一遍实现（不要复制粘贴，先写后对照）
//   2. 需要素材时用 study/07-ml-dl/assets/ 下的文件（路径要写全，从仓库根目录算起）
//   3. 运行：.\build.ps1 07_ml_dl_02_svm -Run
//   4. 结果文件统一写回仓库根目录的 output/ 目录
//
// 验收
//   程序能编译运行，且 OpenCV中的SVM： 的效果能在窗口里看到
// ============================================================================

#include <opencv2/opencv.hpp>
#include <iostream>

using namespace cv;
using namespace std;

int main()
{
    cv::Mat trainData = (cv::Mat_<float>(4, 2) << 1, 1, 
    1, 2, 
    2, 1, 
    2, 2);
    cv::Mat labels = (cv::Mat_<int>(4, 1) << 1, 1, -1, -1);

    // 创建SVM模型 
    cv::Ptr<cv::ml::SVM> svm = cv::ml::SVM::create();
    svm->setKernel(cv::ml::SVM::LINEAR); // 使用线性核，在二维空间使用直线进行分类
    svm->setType(cv::ml::SVM::C_SVC); // 设置分类任务
    svm->setC(1); // 设置误分类的惩罚系数

    // 训练模型  
    svm->train(trainData, cv::ml::ROW_SAMPLE, // 矩阵的每一行代表一个样本 
        labels);

    // 预测新数据 
    cv::Mat testData = (cv::Mat_<float>(1, 2) << 1.8, 1.5);
    float response = svm->predict(testData);
    std::cout << "Predicted label: " << response << std::endl; 

    return 0;
}
