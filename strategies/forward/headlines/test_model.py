from forward import signals as s
from forward.test_signals import NOW


def test_nyt_filters_late_and_stale_articles_and_scores_name_matches():
    xml = b'<rss><channel><item><pubDate>Fri, 25 Dec 2026 19:30:00 GMT</pubDate><title>Doug Collins could resign</title></item><item><pubDate>Sun, 27 Dec 2026 12:00:00 GMT</pubDate><title>Doug Collins is out</title></item></channel></rss>'
    items = s.news(xml, NOW)
    assert len(items) == 1
    assert s.pressure(items, "Doug Collins") > s.pressure(items, "Doug Burgum")
