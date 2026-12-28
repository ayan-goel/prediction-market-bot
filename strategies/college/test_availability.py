from college.availability import parse, burden


def test_status_only_exact_team_and_player_no_fuzzy_join():
    text = """<a id="Test"></a><a href="/sport/basketball/ncaab/teams/main/test-tigers">
              <a href='/sport/basketball/ncaab/players/123/alex-wright' class='player-link'>A. Wright</a>
              <td>F</td><td><b>Out - Foot</b><br>(Mon, Dec 7)</td>"""
    players = parse(text)["test-tigers"]
    assert players == {"alex-wright":"Out"}
    assert burden(players,{"Alex Wright":36}) == .9
    assert burden(players,{"Adam Wright":36}) == 0
