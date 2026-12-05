// ============================================================================
// 练习 26：分水岭算法
// 对应教程：study/05-advanced-image/教程原文.md
// 建议文件名：study/05-advanced-image/code/01_watershed.cpp
//
// 本课要练的 OpenCV API
//   cvtColor、getStructuringElement、morphologyEx、distanceTransform、convertTo、findContours、drawContours、Vec3b、waitKey
//
// 动手步骤
//   1. 按教程原文里的代码块自己敲一遍实现（不要复制粘贴，先写后对照）
//   2. 需要素材时用 study/05-advanced-image/assets/ 下的文件（路径要写全，从仓库根目录算起）
//   3. 运行：.\build.ps1 05_advanced_image_01_watershed -Run
//   4. 结果文件统一写回仓库根目录的 output/ 目录
//
// 验收
//   程序能编译运行，且 分水岭算法 的效果能在窗口里看到
// ============================================================================

#include <opencv2/opencv.hpp>
#include <iostream>

using namespace cv;
using namespace std;

int main()
{
    Mat image = imread("study/05-advanced-image/assets/objects.jpg");
    if (image.empty()) {
        cout << "加载图片错误" << endl;
        return -1;
    }

    // 灰度化
    Mat gray;
    cvtColor(image, gray, COLOR_BGR2GRAY);

    // 二值化
    Mat binary;
    threshold(gray, binary, 0, 255, THRESH_BINARY_INV + THRESH_OTSU);

    imshow("1. Binary", binary);

    // 去噪  形态学开运算
    Mat kernel = getStructuringElement(MORPH_RECT, Size(3, 3));
    morphologyEx(binary, binary, MORPH_OPEN, kernel, Point(-1, -1), 2); // -1 -1代表核的中心，2表示腐蚀核和膨胀都执行两次

    imshow("2. Opening", binary);

    // 计算距离变化 计算每个非0像素距离它最近的零像素的位置
    Mat dist;
    distanceTransform(binary, dist, DIST_L2, 5); // 5代表使用5x5矩阵计算掩码的近似计算
    
    // 归一化距离变化图象
    normalize(dist, dist, 0, 1.0, NORM_MINMAX);
    imshow("3. Distance", dist);

    // 二值化距离变化图像
    threshold(dist, dist, 0.5, 1.0, THRESH_BINARY);
    imshow("4. Foreground Seeds", dist);

    // convertTo()、轮廓检测
    Mat dist_8u;
    dist.convertTo(dist_8u, CV_8U);
    vector<vector<Point>> contours;
    findContours(dist_8u, contours, RETR_EXTERNAL, CHAIN_APPROX_SIMPLE); 

    cout << "前景种子数量：" << contours.size() << endl;

    // 创建标记图像 
    Mat markers = Mat::zeros(dist.size(), CV_32S); 
    for (size_t i = 0; i < contours.size(); i++) {
        drawContours(
        markers, 
        contours, static_cast<int>(i), 
        Scalar(static_cast<int>(i) + 1), 
        -1);
    }

    // 扩大前景范围，避免将目标边缘误标为背景
    Mat expanded;
    dilate(binary, expanded, kernel, Point(-1, -1), 3);

    // 将扩大后仍为黑色的区域标记为确定背景
    int bgLabel = static_cast<int>(contours.size()) + 1;
    markers.setTo(Scalar(bgLabel), expanded == 0);

    // 分水岭算法
    watershed(image, markers);

    // 显示结果
    Mat result = image.clone();
    for (int i = 0; i < markers.rows; i++) {
        for (int j = 0; j < markers.cols; j++) {
            if (markers.at<int>(i, j) == -1) {
                result.at<Vec3b>(i, j) = Vec3b(0, 255, 0); // 标记为绿色
            }
        }
    }
    
    imshow("5. Watershed Result", result);
    waitKey(0);

    return 0;
}
