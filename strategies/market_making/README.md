# Portfolio market making

[Policy and risk logic](pilot.cpp) · [Interface](../../engine/src/pilot.hpp) · [Portfolio tests](test_pilot.cpp) · [Policy tests](test_policy.cpp)

The recorder and simulator use the same C++ policy for passive quotes, inventory and losses. See the [queue and settlement assumptions](../../docs/methods.md). On the [independent recording](../../reports/replication), selective quoting finished at −$5.39 after fees and verified payouts while the corrected baseline finished at +$0.36 after reconciliation. Both still had inventory. The [quiet-book experiment](../slow) uses stricter trade-through evidence and a separate ledger.
