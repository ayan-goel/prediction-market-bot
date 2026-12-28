from forward import signals as s


def test_song_title_matching_keeps_distinct_titles():
    assert s.title("Last Christmas (Single Version)") == s.title("Last Christmas")
    assert s.title("Last Christmas") != s.title("Christmas")
