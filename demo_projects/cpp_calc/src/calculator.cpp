#include "calculator.h"

#include <stdexcept>

namespace calc {

int Calculator::add(int a, int b) const {
    return a + b;
}

int Calculator::multiply(int a, int b) const {
    return a * b;
}

int Calculator::divide(int a, int b) const {
    if (b == 0) {
        throw std::invalid_argument("division by zero");
    }
    return a / b;
}

}  // namespace calc
