// ============================================================================
// 练习 10：5. 轮廓检测
// 对应教程：study/02-image-operator/教程原文.md
// 建议文件名：study/02-image-operator/code/08_contours.cpp
//
// 本课要练的 OpenCV API
//   cvtColor、findContours、drawContours、waitKey、destroyAllWindows
//
// 动手步骤
//   1. 按教程原文里的代码块自己敲一遍实现（不要复制粘贴，先写后对照）
//   2. 需要素材时用 study/02-image-operator/assets/ 下的文件（路径要写全，从仓库根目录算起）
//   3. 运行：.\build.ps1 02_image_operator_08_contours -Run
//   4. 结果文件统一写回仓库根目录的 output/ 目录
//
// 验收
//   程序能编译运行，且 5. 轮廓检测 的效果能在窗口里看到
// ============================================================================

#include <opencv2/opencv.hpp>
#include <iostream>

using namespace cv;
using namespace std;

int main()
{
    Mat image = cv::imread("study/02-image-operator/assets/test.jpg");
    if (image.empty()) {
        cout << "无法加载图像" << endl;
        return -1;
    }

     // 转化为灰度图像
    Mat grayImage;
    cvtColor(image, grayImage, COLOR_BGR2GRAY); 

    // 二值化
    Mat binaryImage;
    threshold(grayImage, binaryImage, 127, 255,
    THRESH_BINARY);

    // 查找轮廓
    vector<vector<Point>> contours; // 存储所有点 
    vector<Vec4i> hierarchy; // 存储轮廓的层级关系 
    /*
    hierarchy[il[0] 下一个同级轮廓的索引
    hierarchy[il[1] 上一个同级轮廓的索引
    hierarchy[il[2] 第一个子轮廓的索引
    hierarchy[i][3] 父轮廓的索引
    */
    
    // 查找轮廓
    findContours(binaryImage, contours, hierarchy, RETR_TREE, CHAIN_APPROX_SIMPLE);

    // 绘制轮廓 
    Mat contourImage = Mat::zeros(image.size(), CV_8UC3); 
    for (size_t i = 0; i < contours.size(); i++)
    {
        drawContours(contourImage, contours, i, Scalar(0,255, 0), 2);
    }

    imshow("Original Image", image);
    imshow("Contours", contourImage);
    waitKey(0);
    destroyAllWindows();    

    return 0;
}
