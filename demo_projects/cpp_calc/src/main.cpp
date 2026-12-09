#include <iostream>

#include "calculator.h"

int main() {
    calc::Calculator calculator;
    std::cout << "3 + 4 = " << calculator.add(3, 4) << std::endl;
    std::cout << "3 * 4 = " << calculator.multiply(3, 4) << std::endl;
    return 0;
}
