"""Offline checks of the public predicates used to build the paper baskets."""

import json

from edge.logic import baskets, write


def kalshi(event, code, rules, kind="greater", low=None, high=None, subtitle=""):
    label = f"{event}-{code}"
    row = dict(id="K:" + label, label=label, main=True, expiry=30, taker=0.07)
    data = dict(
        ticker=label, event_ticker=event, rules_primary=rules, rules_secondary="same",
        market_type="binary", notional_value_dollars="1.0000", strike_type=kind,
        yes_sub_title=subtitle, floor_strike=low, cap_strike=high,
    )
    return row, data


def poly(slug, outcomes, description, **fields):
    row = dict(id="P:" + slug, label=slug + " / " + outcomes[0], main=True, expiry=20, taker=0)
    data = dict(
        slug=slug, outcomes=json.dumps(outcomes), clobTokenIds=json.dumps([slug, "other"]),
        description=description, events=["1"], **fields,
    )
    return row, data


def run(*items):
    rows, data = zip(*items)
    rules = {m.get("ticker", m.get("slug")): m for m in data}
    return list(baskets(rows, rules))


def total(n, series="KXNBATOTAL"):
    return kalshi(
        series + "-26DEC19AAABBB", str(n),
        f"If over {n-.5} total points are scored in the game, then the market resolves to Yes.",
        low=n-.5,
    )


def test_adjacent_only_and_manifest_indices(tmp_path):
    high, mid, low, extra = total(101), total(99), total(95), total(97)
    extra[0]["main"] = False
    mid[0]["expiry"] = 17
    items = [high, extra, mid, low, total(100, "KXNBATOTALPRECISE")]
    results = run(*items)
    assert {(r[3], r[4], r[5]) for r in results} == {
        (1, 17000000, "+3,-2"), (1, 17000000, "+2,-0")
    }
    path = tmp_path / "out.tsv"
    write(path, results)
    lines = path.read_text().splitlines()
    assert all(len(line.split()) == 6 and line.count("\t") == 5 for line in lines)
    catalog = json.loads((tmp_path / "out.tsv.json").read_text())
    assert all(len(catalog[line.split()[0]]) == 4 for line in lines)


def test_incompatible_or_unpriced_strikes_rejected():
    for key, value in [("strike_type", "less"), ("floor_strike", 2),
                       ("rules_secondary", "Different"), ("event_ticker", "X")]:
        high = total(101)
        high[1][key] = value
        assert not run(high, total(99))
    for key, value in [("taker", None), ("expiry", 0), ("id", "K:wrong")]:
        high = total(101)
        high[0][key] = value
        assert not run(high, total(99))


def test_kalshi_sides_require_both_teams():
    def team(code):
        return kalshi("KXNBAGAME-26DEC19AAABBB", code,
                      f"If {code} wins the AAA vs BBB game, then the market resolves to Yes.",
                      "structured", subtitle=code)
    assert not run(team("AAA"), team("CCC"))
    results = run(team("AAA"), team("BBB"))
    assert {(r[3], r[-1]) for r in results} == {(1, "+0,+1"), (1, "-0,-1")}


def test_kalshi_open_tails_and_negative_ranges():
    def band(code, kind, low, high, predicate):
        return kalshi("KXHIGHNY-26DEC18", code,
                      "If the maximum temperature recorded at NYC for Dec 18, 2026, is "
                      + predicate + "° fahrenheit according to The Weather Company, then the market resolves to Yes.",
                      kind, low, high)
    bands = [band("T-2", "less", None, -2, "less than -2"),
             band("B-1.5", "between", -2, -1, "between -2--1"),
             band("B0.5", "between", 0, 1, "between 0-1"),
             band("T1", "greater", 1, None, "greater than 1")]
    assert {r[3] for r in run(*bands)} == {1, 3}
    assert not run(*bands[1:])
    assert not run(bands[0], *bands[2:])
    bands[1][1]["cap_strike"] = 0
    assert not run(*bands)


def test_poly_total_requires_token_order_and_common_rules():
    def line(n):
        return poly(f"nba-aaa-bbb-2026-12-19-total-{n}pt5", ["Over", "Under"],
                    f'This market will resolve to "Over" if AAA and BBB combine to score {n+1} or more points in this game. '
                    f'If the combined total is less than {n+1}, this market will resolve to "Under".',
                    line=n+.5, sportsMarketType="totals", gameStartTime="same",
                    question=f"AAA vs. BBB: O/U {n}.5")
    assert run(line(9), line(10))[0][-1] == "+0,-1"
    for key, value in [("clobTokenIds", '["other","second"]'), ("events", ["27"]),
                       ("line", 99.5), ("description", "First half only")]:
        high = line(10)
        high[1][key] = value
        assert not run(line(9), high)


def test_poly_weather_requires_exact_resolution_unit_and_complete_grid():
    def band(t):
        return poly("lowest-temperature-in-london-on-december-19-2026-" + t.replace("°C", "c").replace(" ", ""),
                    ["Yes", "No"], "The lowest temperature is rounded to the nearest whole degree. "
                    "Each market in this event states its range in whole degrees Celsius.",
                    groupItemTitle=t, negRisk=True)
    items = [band("-1°C or below"), band("0°C"), band("1°C or higher")]
    assert {r[3] for r in run(*items)} == {1, 2}
    assert not run(items[0], items[2])
    for _, m in items:
        m["description"] = "This market uses one decimal place."
    assert not run(*items)


def test_poly_spreads_require_same_side_and_team():
    def spread(team, n, side="home"):
        other = "AAA" if team == "BBB" else "BBB"
        return poly(f"nba-aaa-bbb-2026-12-19-spread-{side}-{n}pt5", [team, other],
                    f'This market will resolve to "{team}" if {team} wins the game by {n+1} or more points.',
                    sportsMarketType="spreads", question=f"Spread: {team} (-{n}.5)",
                    line=-n-.5, gameStartTime="same")
    assert run(spread("AAA", 10), spread("AAA", 11))[0][-1] == "+0,-1"
    assert not run(spread("AAA", 9), spread("BBB", 10, "away"))
    assert not run(spread("AAA", 9), spread("AAA", 10, "away"))


def test_player_ladder_does_not_mix_players_or_stats():
    def threshold(code, count, stat="PTS"):
        return kalshi(f"KXNBA{stat}-26DEC19AAABBB", f"{code}-{count}",
                      f"If {code} records {count}+ points in the game, then the market resolves to Yes.",
                      low=count-.5)
    items = [threshold("A", 5), threshold("B", 10), threshold("A", 10, "AST"), threshold("A", 15)]
    assert [r[-1] for r in run(*items)] == ["+0,-3"]


def test_crypto_prices_and_signed_cpi():
    def above(n):
        return poly(f"bitcoin-above-{n}k-on-december-19-2026", ["Yes", "No"],
                    "Binance 1 minute candle higher than the price specified in the title.",
                    question=f"Will the price of Bitcoin be above ${n},000 on December 19?")
    def cpi(n):
        return kalshi("KXCPI-26DEC", f"T{n}", f"If CPI increases by more than {n}% in December.",
                      low=n)
    assert {r[-1] for r in run(above(42), above(40), cpi(-0.2), cpi(0.1))} == {"+1,-0", "+2,-3"}


def test_poly_draw_fallback_must_cover_cancellation():
    def side(code, fallback="No"):
        clause = "the game ends in a draw" if code == "draw" else f"{code} wins"
        return poly(f"epl-aaa-bbb-2026-12-19-{code}", ["Yes", "No"],
                    f'If {clause}, this market will resolve to "Yes". '
                    'Otherwise, this market will resolve to "No". '
                    'The following no-result provisions apply. '
                    f'If canceled by that time, this market will resolve to "{fallback}". '
                    '90 minutes of regular play plus stoppage time.',
                    groupItemTitle=code, negRisk=True, sportsMarketType="moneyline",
                    gameStartTime="same")
    teams = [side("aaa"), side("bbb")]
    assert not run(*teams)
    assert not run(*teams, side("draw"))
    assert {r[-1] for r in run(*teams, side("draw", "Yes"))} == {"+0,+1,+2", "-0,-1,-2"}


def test_weather_rejects_rule_text_inconsistent_with_bounds():
    def band(code, kind, low, high, predicate):
        return kalshi("KXHIGHNY-26DEC18", code, "If the maximum temperature recorded at NYC is "
                      + predicate + "° fahrenheit according to The Weather Company, then the market resolves to Yes.",
                      kind, low, high)
    assert not run(band("T1", "less", None, 1, "less than 1"),
                   band("B1.5", "between", 1, 2, "between 2-3"),
                   band("T2", "greater", 2, None, "greater than 2"))


def test_public_queries_recover_closed_markets_without_using_results(monkeypatch):
    from edge import logic

    row, data = poly("bitcoin-above-42k-on-december-19-2026", ["Yes", "No"], "same")
    urls = []

    class Response:
        status_code = 200

        def raise_for_status(self):
            pass

        def json(self):
            if len(urls) == 1:
                return []
            return [dict(data, events=[{"id": "1"}], closed=True, outcomePrices="[1,0]")]

    def get(session, url, *, params, timeout, allow_redirects):
        assert not allow_redirects
        urls.append((url, params))
        return Response()

    monkeypatch.setattr(logic.requests.Session, "get", get)
    rules = logic.fetch([row])[data["slug"]]
    assert [params.get("closed") for _, params in urls] == [None, "true"]
    assert "outcomePrices" not in rules and "closed" not in rules
    assert rules["events"] == ["1"]


def test_missing_rules_do_not_truncate_existing_definitions(tmp_path):
    import pytest

    path = tmp_path / "output.tsv"
    path.write_text("existing\n")
    with pytest.raises(ValueError, match="Missing public rule"):
        write(path, baskets([total(101)[0]], {}))
    assert path.read_text() == "existing\n"
