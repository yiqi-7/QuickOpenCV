// ============================================================================
// 练习 36：OpenCV中的PCA：
// 对应教程：study/07-ml-dl/教程原文.md
// 建议文件名：study/07-ml-dl/code/03_pca.cpp
//
// 本课要练的 OpenCV API
//   见教程原文中的代码块
//
// 动手步骤
//   1. 按教程原文里的代码块自己敲一遍实现（不要复制粘贴，先写后对照）
//   2. 需要素材时用 study/07-ml-dl/assets/ 下的文件（路径要写全，从仓库根目录算起）
//   3. 运行：.\build.ps1 07_ml_dl_03_pca -Run
//   4. 结果文件统一写回仓库根目录的 output/ 目录
//
// 验收
//   程序能编译运行，且 OpenCV中的PCA： 的效果能在窗口里看到
// ============================================================================

#include <opencv2/opencv.hpp>
#include <iostream>

using namespace cv;
using namespace std;

int main()
{   
    // 生成数据
    cv::Mat data = (cv::Mat_<float>(4, 2) << 
    1, 2, 
    2, 3, 
    3, 4, 
    4, 5); 

    // 创建PCA对象
    cv::PCA pca(data, cv::Mat(), cv::PCA::DATA_AS_ROW, 1);

    // 投影数据 
    cv::Mat projected = pca.project(data);
    std::cout << "Projectred data: " << projected << std::endl;

    return 0;
}
