#pragma once
#include <chrono>
#include <csignal>
#include <cstdlib>
#include <sys/time.h>

namespace pm {
inline constexpr long long stop_epoch =
#include "../../strategies/forward/stop_epoch.txt"
;

// Wall-clock checks cover laptop resume. A real-time alarm also interrupts
// blocked network calls in either recorder at the project cutoff.
inline void check_deadline() {
    if (std::chrono::system_clock::now().time_since_epoch() >= std::chrono::seconds(stop_epoch))
        std::_Exit(0);
}

inline void arm_deadline() {
    check_deadline();
    auto rest = std::chrono::duration_cast<std::chrono::microseconds>(
        std::chrono::seconds(stop_epoch) - std::chrono::system_clock::now().time_since_epoch()).count();
    if (rest <= 0)
        std::_Exit(0);
    itimerval timer{};
    timer.it_value.tv_sec = rest / 1000000;
    timer.it_value.tv_usec = rest % 1000000;
    if (std::signal(SIGALRM, [](int) { std::_Exit(0); }) == SIG_ERR ||
        setitimer(ITIMER_REAL, &timer, nullptr) != 0)
        std::_Exit(1);
}
} // namespace pm
