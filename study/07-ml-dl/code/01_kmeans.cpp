// ============================================================================
// 练习 34：OpenCV 中的 K-Means：
// 对应教程：study/07-ml-dl/教程原文.md
// 建议文件名：study/07-ml-dl/code/01_kmeans.cpp
//
// 本课要练的 OpenCV API
//   TermCriteria
//
// 动手步骤
//   1. 按教程原文里的代码块自己敲一遍实现（不要复制粘贴，先写后对照）
//   2. 需要素材时用 study/07-ml-dl/assets/ 下的文件（路径要写全，从仓库根目录算起）
//   3. 运行：.\build.ps1 07_ml_dl_01_kmeans -Run
//   4. 结果文件统一写回仓库根目录的 output/ 目录
//
// 验收
//   程序能编译运行，且 OpenCV 中的 K-Means： 的效果能在窗口里看到
// ============================================================================

#include <opencv2/opencv.hpp>
#include <iostream>

using namespace cv;
using namespace std;

int main()
{
    cv::Mat data(100, 2, CV_32F); // 单通道矩阵
    cv::randu(data, cv::Scalar(0, 0), cv::Scalar(100, 100));  // 随机数上下限

    // K和迭代条件 
    int k = 3; // 三个类别
    cv::Mat labels, centers; // 每个类别的编号、最终的聚类中心
    cv::kmeans(data, k, labels, 
        cv::TermCriteria(cv::TermCriteria::EPS + cv::TermCriteria::MAX_ITER, 10, 1.0), // 迭代停止条件
        /*
    EPS	        根据聚类中心的移动距离判断是否停止
    MAX_ITER	根据最大迭代次数判断是否停止
    10	        最大迭代次数为 10
    1.0	        聚类中心移动距离的收敛阈值
        */
         3, cv::KMEANS_PP_CENTERS, centers);

    std::cout << "Labels: " << labels << std::endl;
    std::cout << "Centers: " << centers << std::endl; 

    return 0;
}
