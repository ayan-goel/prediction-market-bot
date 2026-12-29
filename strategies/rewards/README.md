# Liquidity incentives

**Small quotes did not reach the $1 payout minimum in the sampled books.** Of 6,554 active programs on December 28, a uniform sample of 60 left 46 active two-sided markets with at most 1,000 contracts of 24-hour volume. Neither the Premier League nor the college game series returned a listed program in the historical query.

| Virtual contracts per side | Markets reaching $1 | Median projected payout | Largest |
| ---: | ---: | ---: | ---: |
| 1 | 0 | $0 | $0 |
| 10 | 0 | $0 | $0 |
| 100 | 12 | $0 | $8.95 |

The [sample](sample.csv) assumes joining both best prices behind displayed size, holding continuously without fills, identical books for the entire remaining period and no missed snapshots. These are optimistic scenarios. At 100 units a two-sided quote can tie up nearly $100. One adverse fill can cost more than the entire reward. The selected 12 markets are monitored again for depth and changing scores. This subset is biased toward high initial estimates.

[Kalshi’s rules](https://help.kalshi.com/en/articles/13823851-liquidity-incentive-program) list January 1, 2027 as the program end and allow changes. Verify eligibility separately. The [public listing](https://docs.kalshi.com/api-reference/incentive-programs/get-incentives) expresses the period pool in hundredths of a cent. Each sampled program required 1,000 units of depth per side and discounted each tick by 50%. Both sides must qualify. Orders at or above the one-fifth-depth reference get full weight. Beyond that, discount by distance and normalize on each side separately.

[Calculation](pool.py) · [Repeated observations](watch.py) · [Depth tests](test_pool.py) · [Snapshot tests](test_watch.py). No simulated credit is considered an earned reward.
