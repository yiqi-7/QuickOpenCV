#include <iostream>
#include <opencv2/opencv.hpp>

using namespace std;
using namespace cv;

int main()
{
    Mat image = imread("study/01-basics/assets/test.jpg");
    if (image.empty()) {
        cout << "加载图片失败" << endl;
        return -1;
    }

    // 访问像素值                 y(行)，x(列)
    Vec3b pixel = image.at<Vec3b>(100, 100); 
    // Vec3b存储的是BGR
    cout << "B: "  << (int)pixel[0] << ", G: " << (int)pixel[1] << ", R: " << (int)pixel[2] << endl; 

    // 修改像素值
    image.at<Vec3b>(100, 100) = Vec3b(255, 0, 0); // 蓝色

    imshow("Modified Image", image);
    waitKey(0);
    destroyAllWindows();
    
    return 0;
}
