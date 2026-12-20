// D19 隔离参考说明：验证 Python 与 C++ 是否算出同一个结果
// 独立检查由 tools/lesson_reference.py 运行，本文件不调用 work/ 中的 starter。
// 验收摘要：相同 f32 字节精确一致；故意布局错误可检测；真实模型未跑写 NOT_RUN

#include <iostream>

int main() {
    std::cout << "Reference fixture only\n";
    return 0;
}
