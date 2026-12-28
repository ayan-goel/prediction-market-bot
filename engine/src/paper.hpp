#pragma once
#include "replay.hpp"
namespace pm {
struct Quote {
    bool buy;
    Units price, size;
    bool operator==(const Quote &) const = default;
};
using Decision = std::optional<Quote>;
struct View {
    Time now;
    const Book &book;
    Units position;
    bool news;
    std::optional<Units> fair, hedge;
};
struct Strategy {
    virtual Decision quote(const View &) = 0;
    virtual ~Strategy() = default;
};
struct LiveOrders final {
    [[noreturn]] void submit(const Quote &) const {
        // No signing, keys or transport exist here. A mistaken routing call must always fail.
        throw std::logic_error("live orders are disabled");
    }
};
struct Limits {
    Units position = 10 * scale;
    double daily_loss = 5;
    Time latency = 100000;
    double fee_bps = 10;
};
struct Account {
    Units position = 0;
    double cash = 0, fees = 0, equity = 0;
    size_t fills = 0, rejected = 0;
    bool killed = false;
};
class Paper {
    struct Resting {
        Quote q;
        Time arrival;
        Units ahead;
    };
    struct Pending {
        Decision quote;
        Time arrival;
    };
    std::optional<Resting> order;
    std::optional<Pending> pending;
    Limits limits;
    Account account;
    Time day = -1, previous = 0;
    double opening = 0;
    std::string instrument;
    Book last;
    Time last_update = 0;
    void arrive(Time);
    void match(const Print &);

  public:
    explicit Paper(Limits);
    void step(Time, const Market &, std::optional<Print>, Strategy &, bool news = false,
              std::optional<Units> fair = {}, std::optional<Units> hedge = {});
    void kill();
    const Account &state() const { return account; }
};
} // namespace pm
