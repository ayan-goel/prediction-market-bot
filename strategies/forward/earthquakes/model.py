from datetime import datetime, timezone
import math

HISTORY = datetime(2017, 1, 1, tzinfo=timezone.utc).timestamp()


def quake(features, start, end, threshold, now):
    # Estimate intensity from full months preceding this contract. A threshold
    # already crossed in the live catalog is no longer a forward prediction.
    times = [f["properties"]["time"]/1000 for f in features if f["properties"]["mag"] >= threshold]
    if any(start <= t <= now for t in times):
        return None
    cutoff = min(start, now)
    count = sum(HISTORY <= t < cutoff for t in times)
    return -math.expm1(-count * (end - max(start, now)) / (cutoff - HISTORY))
