"""Shared wall-clock cutoff for live collection, independent of the host time zone."""

from pathlib import Path
import signal
import time

STOP = int(Path(__file__).with_name("stop_epoch.txt").read_text())


def check():
    if time.time() >= STOP:
        raise SystemExit(0)


def arm():
    # Interrupt blocking I/O and long sleeps. Recheck wall time after laptop
    # suspension because timer behavior across system sleep differs by host.
    check()
    signal.signal(signal.SIGALRM, exit_now)
    signal.setitimer(signal.ITIMER_REAL, max(.001, STOP-time.time()))


def exit_now(*_):
    raise SystemExit(0)
