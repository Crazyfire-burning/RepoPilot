#include <iostream>

#include "math_utils.h"

int main() {
    demo::Calculator calculator;
    std::cout << calculator.add(2, 3) << std::endl;
    std::cout << demo::square(4) << std::endl;
    return 0;
}
