"""Stable imports for the separately tested forecast families."""

if __package__:
    from .economics.model import BLS, bls, economic
    from .crypto.model import volatility, crypto
    from .earthquakes.model import HISTORY, quake
    from .headlines.model import news, pressure
    from .nba.model import lineup
    from .charts.model import title
else:
    from economics.model import BLS, bls, economic
    from crypto.model import volatility, crypto
    from earthquakes.model import HISTORY, quake
    from headlines.model import news, pressure
    from nba.model import lineup
    from charts.model import title
