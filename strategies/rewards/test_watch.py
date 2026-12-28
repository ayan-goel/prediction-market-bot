from rewards.watch import snapshot


def test_missing_side_means_no_reward_and_no_auto_execution():
    program = dict(id="test",market_ticker="ABC",start_date="2026-12-27T00:00:00Z",
                   end_date="2027-01-01T00:00:00Z",target_size_fp="1000",
                   period_reward=1000000,discount_factor_bps=5000)
    market = dict(ticker="ABC",price_ranges=[dict(start=0,end=1,step=".01")])
    snapshot_data = snapshot(market,dict(yes_dollars=[[".50","5000"]],no_dollars=[]),program,1798500000)
    assert not any(snapshot_data["scenarios"].values())
