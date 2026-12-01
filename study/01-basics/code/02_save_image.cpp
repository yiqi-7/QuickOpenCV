#include <iostream>
#include <opencv2/opencv.hpp>

using namespace cv;
using namespace std;

int main()
{
    Mat image = imread("study/01-basics/assets/test.jpg");

    if (image.empty()) {
        cout << "图像加载失败" << endl;
        return -1;
    }

    // 保存图像 
    bool isSaved = imwrite("study/01-basics/code/save_image.jpg", image);
    if (isSaved) cout << "保存成功" << endl;
    else cout << "保存失败" << endl;

    // 显示图片
    namedWindow("Display Image", WINDOW_AUTOSIZE);
    imshow("Display Image", image);
    
    waitKey(0);
    destroyAllWindows();

    return 0;
} 