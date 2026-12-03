// ============================================================================
// 练习 15：**主要功能**
// 对应教程：study/03-basic-modules/教程原文.md
// 建议文件名：study/03-basic-modules/code/05_calib3d.cpp
//
// 本课要练的 OpenCV API
//   noArray、findFundamentalMat
//
// 动手步骤
//   1. 按教程原文里的代码块自己敲一遍实现（不要复制粘贴，先写后对照）
//   2. 需要素材时用 study/03-basic-modules/assets/ 下的文件（路径要写全，从仓库根目录算起）
//   3. 运行：.\build.ps1 03_basic_modules_05_calib3d -Run
//   4. 结果文件统一写回仓库根目录的 output/ 目录
//
// 验收
//   程序能编译运行，且 **主要功能** 的效果能在窗口里看到
// ============================================================================

#include <opencv2/calib3d.hpp>
#include <opencv2/highgui.hpp>
#include <vector>
#include <iostream>
#include <cmath>


using namespace cv;
using namespace std;

int main()
{
    Mat image1 = imread("study/03-basic-modules/assets/left.jpg");
    Mat image2 = imread("study/03-basic-modules/assets/right.jpg");
    if (image1.empty() || image2.empty()) return -1;

    // 特征点检测
    // 检测器
    Ptr<Feature2D> detector = ORB::create();
    // 关键点 
    vector<KeyPoint> keypointes1, keypointes2;
    // 检测子
    Mat descriptors1, descriptors2; 

    // noArray()表示无掩码，直接对推片进行计算
    detector->detectAndCompute(image1, noArray(), keypointes1, descriptors1);
    detector->detectAndCompute(image2, noArray(), keypointes2, descriptors2);

    // 匹配
    // 暴力匹配器，且使用汉明码进行特征点计算
    BFMatcher matcher(NORM_HAMMING);
    vector<DMatch> matches;
    matcher.match(descriptors1, descriptors2, matches);

    /*
        DMatch成员变量：
        queryIdx: 第一张图片的特征的索引
        trainIdx: 第二张图片的特征的索引
        distance: 两个描述子之间的距离
    */

    // 计算基础矩阵 
    /*
        match:queryIdx  特征点索引
        keypointes1[match.queryIdx] 获取对应的KeyPoint对象
        keypointes1[match.queryIdx].pt 获取特征点的坐标
    */

    vector<Point2f> points1, points2;
    for (const auto& match : matches) {
        points1.push_back(keypointes1[match.queryIdx].pt);
        points2.push_back(keypointes2[match.queryIdx].pt);
    }

    // // 计算基础矩阵 
    // Mat fundamentalMatrix = findFundamentalMat(points1, points2, FM_RANSAC); // 使用 RANSAC 算法鲁棒估计基础矩阵

    // // 输出基础矩阵
    // cout << "Fundamental Matrix: \n" << fundamentalMatrix << endl;

    /*  
        FM_RANSAC：使用 RANSAC，在存在错误匹配的情况下估计基础矩阵
        3.0：判断匹配是否符合几何约束的距离阈值，单位是像素
        0.99：RANSAC 估计过程的目标置信度
        mask：接收每对匹配的筛选标记

        maks中的值：
            1：内点，符合估计出的几何关系
            0：外点，不符合估计出的几何关系
    */
    vector<uchar> mask; 
    Mat fundamentalMatrix = findFundamentalMat(points1, points2, FM_RANSAC, 3.0, 0.99, mask);

    if (fundamentalMatrix.empty()) return -1;

    // 提取被保留的匹配
    vector<DMatch> goodMatches;
    for (size_t i = 0;i < matches.size();++i) {
        if (mask[i]) goodMatches.push_back(matches[i]);
    }
    
    // 分别绘制选前、选后的匹配
    Mat before, after;
    drawMatches(image1, keypointes1, image2, keypointes2, matches, before);
    drawMatches(image1, keypointes1, image2, keypointes2, goodMatches, after);

    cout << "筛选前: " << matches.size() << ", 筛选后：" << goodMatches.size() << endl;

    imshow("Before RANSAC", before);
    imshow("After RANSAC", after);
    waitKey(0);
    destroyAllWindows();

    return 0;
}
