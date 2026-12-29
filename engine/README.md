# Trading engine

The engine records public market activity, maintains local books and simulates resting orders, inventory and settlement. All execution is virtual. The read-only Kalshi key is used for WebSocket data.

| Area | Entry points |
| --- | --- |
| Live sessions | [Python wrapper](python/session.py), [recorder](src/live.cpp), [market discovery](python/universe.py) |
| Market data | [WebSockets](src/socket.cpp), [feed decoding](src/feeds.cpp), [compressed archive](src/archive.cpp) |
| Offline replay | [Portfolio simulator](src/simulate.cpp), [single market](src/backtest.cpp), [parameter sweeps](python/sweep.py) |
| Accounting | [Settlement verification](python/public_results.py), [audit](python/audit.py), [analysis](python/analysis.py) |
| Policies | [C++ market maker](../strategies/market_making), [Python strategies](../strategies) |
| Verification | [Native tests](tests), [setup](../docs/setup.md), [methodology](../docs/methods.md) |

The root CMake project builds these tools. The original `src`, `tests` and `research` paths remain available through links for older commands. Edit implementations here or in the relevant strategy folder. The Python environment and lockfile live under `research/`.

The native recorders compile the [shared stop time](../strategies/forward/stop_epoch.txt) into their binaries. Live Python entry points arm the same deadline. It applies even when a requested duration is longer.
