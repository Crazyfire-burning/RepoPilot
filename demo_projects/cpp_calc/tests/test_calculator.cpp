#include <cassert>
#include <iostream>

#include "calculator.h"

int main() {
    calc::Calculator calculator;
    assert(calculator.add(2, 3) == 5);
    assert(calculator.multiply(4, 5) == 20);
    assert(calculator.divide(10, 2) == 5);
    std::cout << "calculator tests passed" << std::endl;
    return 0;
}
