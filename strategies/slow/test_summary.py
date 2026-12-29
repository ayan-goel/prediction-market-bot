from slow.summary import totals


def test_no_fictitious_fills_from_rewards_or_forecasts():
    rows=[dict(kind="maker_open",data=dict(ticker="T",longshot="ask")),
          dict(kind="reward_panel",data=dict(ticker="T",scenarios={"10":30}))]
    assert totals(rows)["net"] is None
    rows.append(dict(kind="maker_check",data=dict(ticker="T",fills={"bid":None,"ask":60},moves={"ask":-.03})))
    r=totals(rows)
    assert r["filled_sides"] == r["longshot_fills"] == 1 and r["net"] is None
    rows.append(dict(kind="maker_settle",data=dict(ticker="T",net=-.95)))
    assert totals(rows)["net"] == -.95
