# 计算器示例（C/C++ 项目理解）

演示 C++ 的 include、namespace、类、函数与 main 入口识别。

```text
src/
├── calculator.h
├── calculator.cpp
└── main.cpp
tests/test_calculator.cpp
```

使用 CMake 构建（需要本机安装 cmake 与 C++ 编译器）：

```powershell
cmake -S . -B build
cmake --build build
ctest --test-dir build
```
