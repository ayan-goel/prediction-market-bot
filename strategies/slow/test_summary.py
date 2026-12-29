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


def test_shorter_policy_can_lose_when_two_sided_fill_made_money():
    d=dict(ticker="T",bid=.45,ask=.51,rate=0,longshot=None)
    rows=[dict(kind="maker_open",data=d),dict(kind="maker_check",data=dict(
        ticker="T",fills={"bid":26,"ask":400},moves={},
        policies={"five_minute":{"bid":26,"ask":None}})),
        dict(kind="maker_settle",data=dict(ticker="T",outcome=0,net=.06))]
    r=totals(rows)
    assert r["shorter_policies"]["five_minute"]["net"]==-.45
    assert r["net"]==.06
