// Build
// g++ -O2 -std=c++20 -o fizzbuzz fizzbuzz.cpp

// Run
// ./fizzbuzz

#include <cstdio>
#include <cstring>
#include <utility>

void fizzbuzz(int n) {
    const char* a[] = {"", "A"};
    const char* b[] = {"", "B"};

    const char* fa = a[n % 3 == 0];
    const char* fb = b[n % 5 == 0];

    int is_number = (fa[0] == '\0') & (fb[0] == '\0');

    char num[8];
    snprintf(num, sizeof(num), "%d", n);

    // Print letters (empty strings print nothing)
    // Print number only if is_number==1, using printf width trick
    printf("%s%s%.*s\n", fa, fb, is_number * (int)strlen(num), num);
}

int main() {
    []<int... Is>(std::integer_sequence<int, Is...>) {
        (fizzbuzz(Is + 1), ...);
    }(std::make_integer_sequence<int, 100>{});
}

