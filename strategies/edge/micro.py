"""One-minute directional paper signals. Replay owns eligibility, fills and exits.

Prices and volumes describe the YES book. A negative direction buys NO. All
windows end at the decision, and missing lags disable only rules needing them.
"""

from collections.abc import Iterator
from datetime import datetime
from functools import lru_cache
from zoneinfo import ZoneInfo

_EASTERN = ZoneInfo("America/New_York")
# Microdollar quotes imply half-microdollar midpoints. This tolerance absorbs
# float subtraction error without treating the next distinct price as a tie.
_EPS = 1e-10

# Fixed before replay. Use actual US holiday dates under 5 USC 6103(a), even
# when offices observe them on a weekday. Neither venue has to close.
# https://www.law.cornell.edu/uscode/text/5/6103
_HOLIDAYS_2026 = {
    (1, 1),
    (1, 19),
    (2, 16),
    (5, 25),
    (6, 19),
    (7, 4),
    (9, 7),
    (10, 12),
    (11, 11),
    (11, 26),
    (12, 25),
}
# The 2024 announcement fixes the dates and 2 pm ET schedule prospectively.
# https://www.federalreserve.gov/newsevents/pressreleases/monetary20240809a.htm
_FOMC_2026 = {(1, 28), (3, 18), (4, 29), (6, 17), (7, 29), (9, 16), (10, 28), (12, 9)}


@lru_cache(maxsize=512)
def _windows(us: int) -> tuple[str, ...]:
    # Many markets share the same clock. Cache only calendar membership, never quotes.
    local = datetime.fromtimestamp(us // 1_000_000, _EASTERN)
    windows = []
    if local.hour < 6:
        windows.append("flow_overnight")
    elif 12 <= local.hour < 18:
        windows.append("flow_afternoon")
    elif local.hour >= 18:
        windows.append("flow_evening")
    if local.weekday() >= 5:
        windows.append("flow_weekend")
    day = local.month, local.day
    if local.year == 2026 and day in _HOLIDAYS_2026:
        windows.append("flow_holiday")
    if local.year == 2026 and day in _FOMC_2026:
        minute = local.hour * 60 + local.minute
        release = 14 * 60
        if release - 30 <= minute < release:
            windows.append("flow_pre_fomc")
        elif release <= minute < release + 30:
            windows.append("flow_post_fomc")
    return tuple(windows)


def _depleted(price, size, prior_price, prior_size):
    # A new best price exposes a different queue. Its size cannot measure depletion.
    return (
        prior_price is not None
        and prior_size is not None
        and abs(price - prior_price) <= _EPS
        and 4 * size <= prior_size + _EPS
    )


def signals(r: dict) -> Iterator[tuple[str, int, str]]:
    """Yield at most one direction and order style per strategy for this decision."""
    ttl = r["ttl"]
    if ttl is not None and ttl <= 0:
        return

    bq, aq = r["bq"], r["aq"]
    buy, sell = r["buy"], r["sell"]
    volume = buy + sell
    move = None if r["prev_mid"] is None else r["mid"] - r["prev_mid"]
    if move is not None:
        trend = 1 if move > 0 else -1
        if abs(move) >= 0.05 - _EPS:
            yield "jump_fade", -trend, "take"
            yield "jump_follow", trend, "take"
            yield "make_jump_fade", -trend, "make"
            if min(bq, aq) < 25:
                yield "thin_jump_fade", -trend, "take"
            if volume >= 100 - _EPS:
                yield "busy_jump_follow", trend, "take"
            if r["venue"] == "P":
                yield "poly_jump_fade", -trend, "take"
        if (
            abs(move) >= 0.02 - _EPS
            and r["prev_ask"] is not None
            and r["prev_bid"] is not None
        ):
            prior_spread = r["prev_ask"] - r["prev_bid"]
            if r["spread"] - prior_spread >= 0.03 - _EPS:
                yield "spread_shock_fade", -trend, "take"

    if r["mid5"] is not None:
        drift = r["mid"] - r["mid5"]
        side = 1 if drift > 0 else -1
        if abs(drift) >= 0.03 - _EPS:
            yield "five_min_follow", side, "take"
        if abs(drift) >= 0.10 - _EPS:
            yield "five_min_fade", -side, "take"

    book = 0
    if min(bq, aq) > 0 and max(bq, aq) >= 4 * min(bq, aq) - _EPS:
        book = 1 if bq > aq else -1
        yield "book_follow", book, "take"
        yield "book_fade", -book, "take"
        if r["venue"] == "P":
            yield "poly_book", book, "take"
        elif r["venue"] == "K":
            yield "kalshi_book", book, "take"
        if r["spread"] <= 0.01 + _EPS:
            yield "make_book", book, "make"
            # Unknown expiry cannot identify either subsample. No terminal payout
            # is assumed even when the planned exit lies beyond estimated expiry.
            if ttl is not None:
                if ttl <= 3600:
                    yield "make_last_hour", book, "make"
                else:
                    yield "make_before_last_hour", book, "make"

    if volume >= 25 - _EPS and max(buy, sell) >= 4 * min(buy, sell) - _EPS:
        flow = 1 if buy > sell else -1
        yield "flow_follow", flow, "take"
        yield "flow_fade", -flow, "take"
        yield "make_flow_fade", -flow, "make"
        if book == flow:
            yield "book_flow", flow, "take"
        if move is not None and abs(move) < 0.01 - _EPS:
            yield "absorption", -flow, "take"
        for slug in _windows(r["us"]):
            yield slug, flow, "take"

    bid_drop = _depleted(r["bid"], bq, r["prev_bid"], r["prev_bq"])
    ask_drop = _depleted(r["ask"], aq, r["prev_ask"], r["prev_aq"])
    if bid_drop != ask_drop:
        yield "queue_drop", 1 if ask_drop else -1, "take"

    if r["spread"] >= 0.03 - _EPS and min(buy, sell) > 0 and bq != aq:
        yield "make_wide", 1 if bq < aq else -1, "make"


# Register even calendar slices with no observations so the report can distinguish
# an untested hypothesis from a tested loss. Each tuple also states a follow-up test.
_FLOW = "Follow the side with at least 80% of volume when 25 or more contracts trade in a minute"
_BOOK = "Buy YES when bid size is at least four times ask size and NO for the reverse"
_MAKE = "Join the deeper side at a size ratio of at least four to one and a spread of at most 1¢"
_JUMP = "Fade a one-minute midpoint move of at least 5¢"

STRATEGIES = {
    "jump_fade": (
        "A sudden move can overshoot as liquidity disappears.",
        _JUMP + ".",
        "Fresh news can make a jump permanent.",
        "Check whether both executable prices recover after the jump.",
    ),
    "jump_follow": (
        "A large repricing may take more than a minute.",
        "Follow a one-minute midpoint move of at least 5¢.",
        "A single widening quote can move the midpoint.",
        "Repeat with both quotes moving in the same direction.",
    ),
    "thin_jump_fade": (
        "A shallow book may amplify temporary moves.",
        _JUMP + " when either touch has fewer than 25 contracts.",
        "The thin side may also block an exit.",
        "Compare recovery and failed exits against jumps in deeper books.",
    ),
    "busy_jump_follow": (
        "Heavy trading may confirm a durable price change.",
        "Follow a one-minute midpoint move of at least 5¢ on at least 100 contracts that minute.",
        "Volume can peak at the end of a move.",
        "Compare continuation against equally large moves with lower turnover.",
    ),
    "five_min_fade": (
        "Large five-minute moves may reflect temporary overshooting.",
        "Fade a five-minute midpoint change of at least 10¢.",
        "The endpoints can straddle a genuine change in the event.",
        "Check whether reversals persist outside scheduled news windows.",
    ),
    "five_min_follow": (
        "A slow repricing may persist into the next minute.",
        "Follow a five-minute midpoint change of at least 3¢.",
        "A single jump could account for the entire move.",
        "Compare gradual paths with moves concentrated in the final minute.",
    ),
    "spread_shock_fade": (
        "A withdrawn quote can briefly distort the midpoint.",
        "Fade a one-minute midpoint change of at least 2¢ if the spread widens by at least 3¢.",
        "Crossing the wider spread can consume the reversal.",
        "Measure whether the entry and exit quotes recover enough to cover both crossings.",
    ),
    "book_follow": (
        "The smaller queue may disappear first.",
        _BOOK + ".",
        "Large displayed orders may disappear before trading.",
        "Check whether the thinner side trades through before the deeper side.",
    ),
    "book_fade": (
        "A large displayed queue may draw trades that overwhelm it.",
        "Buy NO when bid size is at least four times ask size and YES for the reverse.",
        "The larger queue can instead support the price.",
        "Compare outcomes with and without opposing prints at the larger queue.",
    ),
    "flow_follow": (
        "Aggressive traders may split an order over several minutes.",
        _FLOW + ".",
        "One large trade can dominate the minute.",
        "Repeat with a minimum count of distinct prints.",
    ),
    "flow_fade": (
        "One-sided demand may move prices temporarily.",
        "Fade the side with at least 80% of volume when 25 or more contracts trade in a minute.",
        "Informed traders can sustain one-sided demand.",
        "Check whether prices recover when the dominant flow stops.",
    ),
    "book_flow": (
        "Resting depth and aggressive trades together may predict continuation.",
        _FLOW + " when the supporting queue is at least four times the opposite queue.",
        "Both signals could reflect the same trade removing depth.",
        "Compare against the flow rule alone on independent events.",
    ),
    "absorption": (
        "One-sided trades with little price impact may face strong opposing liquidity.",
        "Fade at least 80% one-way flow on 25 or more contracts if the minute move is under 1¢.",
        "Midpoint stability does not establish that liquidity replenished.",
        "Track the queue after each print to verify replenishment.",
    ),
    "queue_drop": (
        "A depleted queue may soon lose its price level.",
        "Buy YES for an ask size drop of at least 75% in one minute at the same price, "
        "NO for a bid drop. Skip simultaneous drops.",
        "Cancellations and intervening quote changes can mimic trades.",
        "Verify that prints consumed size while the level stayed in place.",
    ),
    "make_book": (
        "Joining the stronger side of a tight book may avoid paying the spread.",
        _MAKE + ".",
        "A long queue may fill only during a reversal.",
        "Compare filled orders with every signal and measure adverse moves after fills.",
    ),
    "make_flow_fade": (
        "Providing liquidity against one-sided flow may earn a better reversal price.",
        "Join against at least 80% one-way flow on at least 25 contracts in the last minute.",
        "Continued selling or buying can overwhelm the resting order.",
        "Compare passive and aggressive fades at the same decisions.",
    ),
    "make_jump_fade": (
        "A resting order may improve the entry price after an overshoot.",
        _JUMP + " with a resting order.",
        "Fast reversals may leave the order unfilled.",
        "Compare realized fills with missed reversals after the same jumps.",
    ),
    "make_wide": (
        "A short queue and two-way activity may allow spread capture.",
        "Join the shorter queue at spreads of at least 3¢ with buys and sells in the last minute. "
        "Skip equal queues.",
        "Earlier trades can occur far from the current quotes.",
        "Restrict prints to current prices and check whether fills still cover exits.",
    ),
    "make_last_hour": (
        "Near expiry a tight book may attract enough trades to reach a resting order.",
        _MAKE + " in the final hour before listed expiry.",
        "Listed expiry may differ from the last trade or settlement.",
        "Compare failed exits and verified payouts with earlier quotes.",
    ),
    "make_before_last_hour": (
        "Earlier quotes may avoid the risk of final repricing.",
        _MAKE + " with more than one hour left to listed expiry.",
        "The event can resolve ahead of schedule.",
        "Match earlier quotes to last-hour quotes by event and price.",
    ),
    "poly_book": (
        "Polymarket depth may predict which side moves next.",
        _BOOK + " on Polymarket only.",
        "Listed markets and tick sizes differ across venues.",
        "Compare matched events with similar spreads on both venues.",
    ),
    "kalshi_book": (
        "Kalshi depth may predict short-term moves after fees.",
        _BOOK + " on Kalshi only.",
        "Series fees and trading intensity vary.",
        "Check the effect across series with comparable fee schedules.",
    ),
    "poly_jump_fade": (
        "Polymarket prices may rebound after an abrupt move.",
        _JUMP + " on Polymarket only.",
        "A few fast markets could drive the result.",
        "Repeat after removing each dominant event in turn.",
    ),
    "flow_afternoon": (
        "US afternoon activity may support continued trading in one direction.",
        _FLOW + " from noon until 6 pm Eastern.",
        "Afternoon events can dominate the mix.",
        "Compare with evenings on the same markets over several days.",
    ),
    "flow_evening": (
        "Evening traders may respond gradually to new information.",
        _FLOW + " from 6 pm until midnight Eastern.",
        "Live sports schedules can concentrate evening trades.",
        "Compare sports and other markets across independent evenings.",
    ),
    "flow_overnight": (
        "Overnight liquidity may adjust slowly to aggressive trades.",
        _FLOW + " from midnight until 6 am Eastern.",
        "Wide overnight spreads can erase continuation gains.",
        "Compare against daytime observations at similar spreads.",
    ),
    "flow_weekend": (
        "Weekend staffing may slow adjustment to order flow.",
        _FLOW + " on Saturdays and Sundays Eastern time.",
        "Weekend events may differ from weekday events.",
        "Collect multiple weekends and match weekday markets by category.",
    ),
    "flow_holiday": (
        "US holidays may leave fewer traders to absorb one-sided demand.",
        _FLOW + " on 2026 US federal holiday dates in Eastern time.",
        "Observed office closures may fall on different dates.",
        "Compare multiple holidays with nearby ordinary days of the same week.",
    ),
    "flow_pre_fomc": (
        "Positioning may persist ahead of scheduled Fed statements.",
        _FLOW
        + " in the half hour before scheduled 2026 Fed statements at 2 pm Eastern.",
        "The window includes markets with little exposure to interest rates.",
        "Compare rate-sensitive markets with unrelated events across meetings.",
    ),
    "flow_post_fomc": (
        "The response to a Fed statement may spread across several minutes.",
        _FLOW
        + " in the half hour starting at 2 pm Eastern on scheduled 2026 Fed statement dates.",
        "The first volume window covers the prior minute and can miss the release.",
        "Retest after the first full minute of trading following each release.",
    ),
}
