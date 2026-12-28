#include "paper.hpp"
#include <cmath>
namespace pm {
Paper::Paper(Limits l) : limits(l) {
    // Bound position arithmetic and reject NaN, which would silently bypass loss checks.
    if (l.position <= 0 || l.position > INT64_MAX / 2 || l.daily_loss <= 0 ||
        !std::isfinite(l.daily_loss) || l.latency < 0 || l.latency > 60000000 ||
        !std::isfinite(l.fee_bps) || l.fee_bps < 0 || l.fee_bps > 10000)
        throw std::invalid_argument("invalid simulation limits");
}
void Paper::kill() {
    // Latched until a new run. Neither a day boundary nor a delayed message may restore an order.
    account.killed = true;
    pending.reset();
    order.reset();
}
void Paper::arrive(Time t) {
    if (!pending || pending->arrival > t)
        return;
    auto request = *pending;
    pending.reset();
    order.reset();
    if (!request.quote)
        return;
    auto q = *request.quote;
    // A fill during cancel latency can consume capacity. Revalidate on arrival, before joining.
    if (q.size <= 0 || q.size > limits.position - (q.buy ? account.position : -account.position) ||
        q.price <= 0 || q.price >= scale || !last.valid() ||
        (q.buy ? q.price >= last.ask() : q.price <= last.bid())) {
        ++account.rejected;
        return;
    }
    auto &side = q.buy ? last.bids : last.asks;
    order = Resting{q, request.arrival, side.contains(q.price) ? side.at(q.price) : 0};
}
void Paper::match(const Print &p) {
    if (!order || p.exchange < order->arrival)
        return;
    auto &q = order->q;
    if (q.buy == p.buy || (q.buy ? p.price > q.price : p.price < q.price))
        return;
    // Only observed prints reduce FIFO ahead. A trade through the limit cleared that level.
    // Never infer a fill from a disappearing snapshot or from delayed pre-arrival trades.
    if (p.price != q.price)
        order->ahead = 0;
    auto consumed = std::min(p.size, order->ahead);
    order->ahead -= consumed;
    auto filled = std::min(q.size, p.size - consumed);
    if (!filled)
        return;
    auto notional = (filled / double(scale)) * (q.price / double(scale));
    auto fee = notional * limits.fee_bps / 10000;
    account.fees += fee;
    account.position += q.buy ? filled : -filled;
    account.cash += (q.buy ? -notional : notional) - fee;
    ++account.fills;
    q.size -= filled;
    if (!q.size)
        order.reset();
}
void Paper::step(Time t, const Market &m, std::optional<Print> print, Strategy &strategy, bool news,
                 std::optional<Units> fair, std::optional<Units> hedge) {
    if (account.killed)
        return;
    if (instrument.empty())
        instrument = m.name;
    if (instrument != m.name || t < previous)
        throw std::logic_error("expected one chronological market");
    previous = t;
    if (day != t / 86400000000LL) {
        day = t / 86400000000LL;
        opening = account.equity;
    }
    // Cancel on stale data. Do not bridge a blind interval with a fictional queue position.
    if ((last_update && t - last_update > 15000000) || !m.book.valid() ||
        t - m.updated > 15000000) {
        pending.reset();
        order.reset();
        last = {};
        if (!m.book.valid() || t - m.updated > 15000000)
            return;
    }
    // A request already in flight sees only the previous book before this event is processed.
    arrive(t);
    if (print)
        match(*print);
    last = m.book;
    last_update = m.updated;
    // Mark long inventory at the bid and shorts at the ask to include the cost of crossing.
    auto mark = account.position >= 0 ? last.bid() : last.ask();
    account.equity = account.cash + (account.position / double(scale)) * (mark / double(scale));
    if (opening - account.equity >= limits.daily_loss) {
        kill();
        return;
    }
    if (pending)
        return;
    Decision desired = strategy.quote({t, last, account.position, news, fair, hedge});
    if (news)
        desired.reset();
    if ((!desired && !order) || (order && desired == order->q))
        return;
    pending = Pending{desired, t + limits.latency};
    arrive(t);
}
} // namespace pm
