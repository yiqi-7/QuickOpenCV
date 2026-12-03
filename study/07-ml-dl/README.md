# 07 · C++ OpenCV 机器学习与深度学习

- 教程：<https://www.runoob.com/opencv/cpp-opencv-ml-deep-learning.html>
- 本地离线版：[教程原文.md](教程原文.md)（完整抓取，断网可读）
- 独立构建：[`CMakeLists.txt`](CMakeLists.txt) + [`build.ps1`](build.ps1)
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
3. 用 `study/07-ml-dl/assets/mobilenetv2-7.onnx` 跑推理，取出 1000 维输出，打印 top-5 的类别名和概率（`image.jpg` 应识别为 lemon）

## 常见坑

- 特征矩阵用 `CV_64F` 训练 `ml` 模块的模型，会在 `train` 时直接断言失败，必须 `convertTo(CV_32F)`
- 标签类型是 `CV_32S` 不是 `CV_32F`（分类任务）
- `ANN_MLP::setLayerSizes` 的 `Mat` 要包含输入层和输出层，例如 `Mat({3, 8, 2})`
- DNN 的 `blobFromImage` 参数（尺寸、缩放、`swapRB`）必须和模型导出时一致，否则推理不报错但结果全错
- `study/07-ml-dl/assets/mobilenetv2-7.onnx` 输出的是**未归一化的 logits**，必须自己做 softmax 才是概率；不做会看到超过 100% 的分数
- `study/07-ml-dl/assets/tiny_classifier.onnx` 是随机权重的测试模型，形状真实但**没有语义**，不要拿它的分类结果当真

## 代码放这里

本单元的示例文件已经预创建在 `code/` 目录中；文件目前只保留练习说明，你负责把教程代码写进去：

```text
study/07-ml-dl/code/01_kmeans.cpp
study/07-ml-dl/code/02_svm.cpp
study/07-ml-dl/code/03_pca.cpp
study/07-ml-dl/code/04_dnn_load.cpp
study/07-ml-dl/code/05_dnn_classification.cpp
study/07-ml-dl/code/06_yolo_detection.cpp
```

### 在本目录编译

```powershell
.\build.ps1 -List
.\build.ps1 01_kmeans -Run
```

也可以手动使用本目录的 `CMakeLists.txt`：

```powershell
cmake -S . -B build -G "Visual Studio 16 2019" -A x64 -DOpenCV_DIR=E:/opencv/cmake/opencv4
cmake --build build --config Release --target 01_kmeans
```

> 运行时脚本会自动把工作目录切换到仓库根目录，所以教程中的 `study/.../assets/` 和 `output/` 路径可以直接使用。
