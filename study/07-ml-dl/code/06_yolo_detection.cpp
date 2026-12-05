// ============================================================================
// 练习 39：YOLO目标检测：
// 对应教程：study/07-ml-dl/教程原文.md
// 建议文件名：study/07-ml-dl/code/06_yolo_detection.cpp
//
// 本课要练的 OpenCV API
//   getUnconnectedOutLayersNames、colRange、waitKey
//
// 动手步骤
//   1. 按教程原文里的代码块自己敲一遍实现（不要复制粘贴，先写后对照）
//   2. 需要素材时用 study/07-ml-dl/assets/ 下的文件（路径要写全，从仓库根目录算起）
//   3. 运行：.\build.ps1 07_ml_dl_06_yolo_detection -Run
//   4. 结果文件统一写回仓库根目录的 output/ 目录
//
// 验收
//   程序能编译运行，且 YOLO目标检测： 的效果能在窗口里看到
// ============================================================================

#include <opencv2/opencv.hpp>
#include <opencv2/dnn.hpp>
#include <vector>
#include <iostream>

using namespace cv;
using namespace std;

int main()
{
    cv::dnn::Net net = cv::dnn::readNetFromDarknet(
        "study/07-ml-dl/assets/yolov3-tiny.cfg",
        "study/07-ml-dl/assets/yolov3-tiny.weights"
    );
    if (net.empty()) {
        std::cerr << "加载模型失败" << std::endl; 
        return -1;
    }

    // 加载图片
    cv::Mat image = cv::imread("study/07-ml-dl/assets/image.jpg");
    if (image.empty()) {
        std::cerr << "加载图片错误" << std::endl;
        return -1;
    }

    // 预处理图像 
    cv::Mat blob = cv::dnn::blobFromImage(image, 1/255.0, cv::Size(416, 416), cv::Scalar(0, 0,0), true, false);

    // 输入
    net.setInput(blob);

    // 前向传播
    std::vector<cv::Mat> outs;
    net.forward(outs, net.getUnconnectedOutLayersNames());

    // 做NMS（非极大值抑制）
    // 1.所有超过阈值的候选
    std::vector<int> classIds;
    std::vector<float> confidences;
    std::vector<cv::Rect> boxes; 

    // 解析检测结果 
    for (size_t i = 0; i < outs.size(); ++i) {
        float *data = (float*)outs[i].data;
        for (int j = 0; j < outs[i].rows; ++j, data += outs[i].cols) 
        {
            // 下面解锁一个候选框
            
            // 提取类别的得分
            cv::Mat socres = outs[i].row(j).colRange(5, outs[i].cols); // 第五列到最后一列

            // 获取最高得分的类别
            cv::Point classIdPoint; 
            double confidence; 
            cv::minMaxLoc(socres, 0, &confidence, 0, &classIdPoint);

            // 将预测框转化为原图坐标
            if (confidence > 0.5) {
                int centerX = (int)(data[0] * image.cols);
                int centerY = (int)(data[1] * image.rows);
                int width = (int)(data[2] * image.cols);
                int height = (int)(data[3] * image.rows);
                int left = centerX - width / 2;
                int top = centerY - height / 2;
                
                // 保存检测信息
                classIds.push_back(classIdPoint.x);
                confidences.push_back((float)confidence);
                boxes.push_back(cv::Rect(left, top, width, height));
            }
        }
    }


    // 2.NMS去重复框
    std::vector<int> indices;
    cv::dnn::NMSBoxes(
        boxes,          // 所有候选框
        confidences,    // 每个候选框的置信度
        0.5f,           // 置信度阈值
        0.4f,           // NMS的IoU阈值
        indices);       // 最终的保留框索引
    
    // 3.只画保留下来的
    for (int idx : indices) {
        cv::rectangle(image, boxes[idx], cv::Scalar(0, 255, 0), 2);
    }

    cv::imshow("Detection", image);
    cv::waitKey(0);

    return 0;
}
