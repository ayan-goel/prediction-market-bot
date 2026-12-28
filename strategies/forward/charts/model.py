import re


def title(text):
    text = re.sub(r"\s*\((?:single|single version)\)$", "", text.casefold())
    return re.sub("[^a-z0-9]", "", text)
