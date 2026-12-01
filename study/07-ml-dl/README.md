# 07 · C++ OpenCV 机器学习与深度学习

- 教程：<https://www.runoob.com/opencv/cpp-opencv-ml-deep-learning.html>
- 难度：★★★★☆
- 与本仓库的关系：`src/09` 已经跑通 ONNX 推理流程，这里往前补**传统机器学习**，往后补**检测输出解码**。

## 目标清单

### `ml` 模块（传统机器学习）

- [ ] 用 `ml::KNearest` 做二分类，理解 `train` / `findNearest` 的输入格式
- [ ] 用 `ml::SVM` 做线性可分数据，调 `C` 看间隔变化
- [ ] 用 `ml::ANN_MLP` 训练一个小多层感知机
- [ ] 用 `ml::RTrees` / `ml::Boost` 对比同一份数据的表现
- [ ] `ml::StatModel` 的 `save` / `load`，把训练好的模型存成 `.yml`
- [ ] 用 `ml::TrainData::create` 组织特征和标签，并做训练集/测试集划分

### 数据准备（这一步最容易被忽略）

- [ ] 特征矩阵必须是 `CV_32F`，一行一个样本
- [ ] 标签矩阵是 `N×1` 的 `CV_32S`（分类）
- [ ] 归一化：`normalize` 到 [0,1]，或减均值除标准差
- [ ] 用 `randu` / `randn` 造合成数据，验证模型能不能学到规律

### DNN 推理

- [ ] `readNetFromONNX` + `blobFromImage` + `forward`（`src/09` 已做）
- [ ] `net.getLayerNames()` 和 `getUnconnectedOutLayersNames()` 的区别
- [ ] `outputs[i].size[d]` 逐维读形状，判断输出是分类还是检测
- [ ] 对“检测型”输出做 NMS：`cv::dnn::NMSBoxes`
- [ ] `setPreferableBackend(DNN_BACKEND_OPENCV)` 与 `DNN_TARGET_CPU` / `DNN_TARGET_OPENCL`

## 关键 API

| API | 用途 | 注意 |
|---|---|---|
| `ml::KNearest::create()` | KNN | `setDefaultK` |
| `ml::SVM::create()` | SVM | `setType` / `setKernel` / `setC` |
| `ml::ANN_MLP::create()` | 神经网络 | `setLayerSizes` 要包含输入输出层 |
| `ml::TrainData::create` | 组织数据 | 样本是行，特征是列 |
| `normalize` | 归一化 | 训练和推理要用同一套参数 |
| `dnn::NMSBoxes` | 非极大值抑制 | 需要 `score` 和阈值 |
| `net.setInput` | 设置输入 | blob 形状必须匹配模型 |

## 动手任务

1. 造两类二维点（比如以 (2,2) 和 (8,8) 为中心的高斯分布），用 KNN 和 SVM 各训练一次，把决策边界画出来存图
2. 把训练好的 SVM 用 `save` 存到 `output/07_svm.yml`，重启程序后再 `load` 并预测同一个点，结果应该一致
3. 用 `assets/tiny_classifier.onnx` 跑推理，取出 1000 维输出，打印 top-5 的索引和分数

## 常见坑

- 特征矩阵用 `CV_64F` 训练 `ml` 模块的模型，会在 `train` 时直接断言失败，必须 `convertTo(CV_32F)`
- 标签类型是 `CV_32S` 不是 `CV_32F`（分类任务）
- `ANN_MLP::setLayerSizes` 的 `Mat` 要包含输入层和输出层，例如 `Mat({3, 8, 2})`
- DNN 的 `blobFromImage` 参数（尺寸、缩放、`swapRB`）必须和模型导出时一致，否则推理不报错但结果全错
- `assets/tiny_classifier.onnx` 是随机权重的测试模型，形状真实但**没有语义**，不要拿它的分类结果当真

## 代码放这里

```text
study/07-ml-dl/code/svm_demo.cpp
        ↓
.\build.ps1 07_ml_dl_svm_demo -Run
```
