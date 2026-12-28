from datetime import datetime
from zoneinfo import ZoneInfo
import pytest
from forward import deadline, live


def test_stop_is_exclusive_and_network_is_blocked(monkeypatch):
    end = datetime(2027,1,24,23,59,tzinfo=ZoneInfo("America/New_York")).timestamp()
    assert deadline.STOP == end
    monkeypatch.setattr(deadline.time, "time", lambda: end)
    with pytest.raises(SystemExit):
        deadline.arm()
    with pytest.raises(SystemExit):
        live.get("https://example.invalid")


def test_expiration_interrupts_sleep_even_without_network(tmp_path):
    import subprocess, sys
    from pathlib import Path
    p = subprocess.run([sys.executable, "-c", """
import time
from forward import deadline
deadline.STOP=time.time()+.1
deadline.arm()
time.sleep(3)
raise AssertionError("did not exit")
"""], cwd=Path(__file__).resolve().parents[1], timeout=2)
    assert p.returncode == 0
