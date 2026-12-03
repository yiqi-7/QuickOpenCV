# 素材目录

本课程的大部分示例都能自行生成演示图像，不要求预先下载数据集。以下图片已下载到本目录，可直接使用。

| 文件 | 类型 | 建议用途 |
|---|---|---|
| `sample.jpg` | 彩色照片 | `01_image_io`、`04_imgproc_pipeline`：读写、滤波、阈值、边缘 |
| `butterfly.jpg` | 彩色照片 | 对比不同内容下的阈值 / Canny 效果 |
| `baboon.jpg` | 彩色纹理 | `03_pixel_access`：像素遍历与性能对比 |
| `box.png` | 灰度模板图 | `07_features2d_orb`：特征匹配模板 |
| `box_in_scene.png` | 灰度场景图 | `07_features2d_orb`：特征匹配场景 |
| `chessboard.png` | 棋盘格 | `08_calib3d_pnp` 拓展：角点检测 |
| `calib_left01.jpg` | 棋盘格照片 | 相机标定的真实输入示例 |
| `sudoku.png` | 文档图像 | 自适应阈值、形态学处理拓展 |
| `tiny_classifier.onnx` | ONNX 模型（73 KB） | `09_dnn_onnx`：随机权重，仅用于跑通推理流程，输出无实际意义 |

可选素材（需要时自行准备）：

- `sample.mp4`：视频文件，可在 `05_videoio_camera` 的扩展练习中读取（需要 ffmpeg 插件 DLL）。

**可用的真实 DNN 模型不在本目录**，见：

| 文件 | 说明 |
|---|---|
| `study/03-basic-modules/assets/mobilenetv2-7.onnx` | MobileNetV2，13.6 MB，真实权重，输入 224x224，输出 1000 类 |
| `study/03-basic-modules/assets/squeezenet1.0-8.onnx` | SqueezeNet，4.7 MB，末尾自带 softmax |
| `study/03-basic-modules/assets/imagenet_classes.txt` | ImageNet 1000 个类别名称 |

`study/07-ml-dl/assets/` 下有同样的 `mobilenetv2-7.onnx` 和 `imagenet_classes.txt` 副本，供该单元使用。

图片来源：OpenCV 官方示例数据（<https://github.com/opencv/opencv/tree/4.x/samples/data>），遵循其仓库许可，仅用于教学。模型来自 ONNX Model Zoo（<https://github.com/onnx/models>），遵循 Apache-2.0 许可。

运行程序时可以通过命令行参数指定素材路径，例如：

```powershell
.\build\Release\01_image_io.exe assets\sample.jpg
```
