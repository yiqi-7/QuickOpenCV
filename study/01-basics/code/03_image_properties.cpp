#include <opencv2/opencv.hpp>
#include <iostream>

using namespace cv;
using namespace std;

int main()
{
    Mat image = imread("study/01-basics/assets/test.jpg");
    if (image.empty()) {
        cout << "无法加载图片" << endl;
        return 1;
    }

    int width = image.cols; // 图像宽
    int height = image.rows; // 图像高
    int channels = image.channels(); // 通道数 

    cout << "图像宽度：" << width << endl;
    cout << "图像高度：" << height << endl;
    cout << "图像通道数：" << channels << endl;

    return 0;
}   