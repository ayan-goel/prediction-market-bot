from baseball.archive import event_key, get_json


def test_key_uses_eastern_time_and_both_teams():
    game = {"gameDate": "2026-08-25T01:40:00Z", "teams": {
        "away": {"team": {"id": 143}}, "home": {"team": {"id": 136}}}}
    assert event_key(game, {143: "PHI", 136: "SEA"}) == "KXMLBGAME-26AUG242140PHISEA"


def test_offline_requires_cached_response(tmp_path):
    import pytest
    with pytest.raises(FileNotFoundError):
        get_json(None, tmp_path, "missing", "unused")
