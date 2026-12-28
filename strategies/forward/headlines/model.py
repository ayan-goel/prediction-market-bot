from email.utils import parsedate_to_datetime
import re
import xml.etree.ElementTree as ET


def news(xml, now):
    items = []
    for item in ET.fromstring(xml).findall("./channel/item"):
        at = parsedate_to_datetime(item.findtext("pubDate")).timestamp()
        if 0 <= now - at <= 7*86400:
            text = " ".join(item.findtext(k, "") for k in ("title", "description"))
            items.append((at, text.casefold()))
    if not items:
        raise ValueError("no recent reporting")
    return items


def pressure(items, name):
    # A literal name and departure terms in the same item are a weak signal,
    # never treated as evidence that the contract has resolved.
    matches = [text for _, text in items if name.casefold() in text]
    departures = sum(bool(re.search(r"\b(resign\w*|fired|oust\w*|steps? down|quit\w*)\b", text))
                     for text in matches)
    return min(1.5, .12*len(matches) + .6*departures)
