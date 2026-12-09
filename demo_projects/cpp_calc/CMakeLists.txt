cmake_minimum_required(VERSION 3.16)
project(calc_demo CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_library(calculator src/calculator.cpp)
target_include_directories(calculator PUBLIC src)

add_executable(calc src/main.cpp)
target_link_libraries(calc PRIVATE calculator)

enable_testing()
add_executable(test_calculator tests/test_calculator.cpp)
target_link_libraries(test_calculator PRIVATE calculator)
add_test(NAME calculator_tests COMMAND test_calculator)
