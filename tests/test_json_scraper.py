# tests/test_json_scraper.py
# Offline tests for the JSON scraper, using a tiny hand-made match.
#
# Run from the project root:  python -m unittest discover tests

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from scrapers.json_scraper import format_team_stat, player_frames, shots, team_frame

META = [
    {"title": "General", "stats": [
        {"name": "minutesPlayed", "title": "Mins Played", "units": "Minutes"},
        {"name": "stintTwo", "title": "Stint Two", "units": "Seconds"},
    ]},
    {"title": "Scoring", "stats": [{"name": "tries", "title": "Tries"}]},
    {"title": "Fantasy", "stats": [{"name": "fantasyPointsTotal", "title": "Total Points"}]},
    {"title": "Defence", "stats": [
        {"name": "tackleEfficiency", "title": "Tackle Efficiency", "type": "Percentage"},
    ]},
]

MATCH = {
    "matchId": 20171113010,
    "roundTitle": "Grand Final",
    "homeTeam": {
        "nickName": "Storm", "teamId": 1, "score": 34,
        "players": [{"playerId": 500608, "firstName": "Billy", "lastName": "Slater",
                     "number": 1, "position": "Fullback"}],
        "scoring": {"tries": {"made": 6}, "conversions": {"made": 5, "attempts": 6},
                    "halfTimeScore": 18},
    },
    "awayTeam": {
        "nickName": "Cowboys", "teamId": 2, "score": 6,
        "players": [{"playerId": 500281, "firstName": "Lachlan", "lastName": "Coote",
                     "number": 1, "position": "Fullback"}],
        "scoring": {"tries": {"made": 1}, "conversions": {"made": 1, "attempts": 1},
                    "halfTimeScore": 0},
    },
    "timeline": [{"type": "SinBin", "teamId": 2}],
    "stats": {
        "players": {
            "meta": META,
            "homeTeam": [{"playerId": 500608, "minutesPlayed": 80, "tries": 1,
                          "fantasyPointsTotal": 51, "tackleEfficiency": 66.67}],
            "awayTeam": [{"playerId": 500281, "minutesPlayed": 80, "tries": 0,
                          "fantasyPointsTotal": 30, "tackleEfficiency": 90.0}],
        },
        "groups": [{"title": "Attack", "stats": [
            {"title": "All Run Metres", "type": "Number",
             "homeValue": {"value": 1918.0}, "awayValue": {"value": 1664.0}},
            {"title": "Time In Possession", "type": "Number", "units": "Minutes",
             "homeValue": {"value": 1674.0}, "awayValue": {"value": 1754.0}},
            {"title": "Used", "type": "Number",
             "homeValue": {"value": 9.0}, "awayValue": {"value": 8.0}},
        ]}],
    },
}


class PlayerFrameTests(unittest.TestCase):
    def setUp(self):
        self.home, self.away = player_frames(MATCH, "2017", "30")
        self.slater = self.home.iloc[0]

    def test_identity_comes_from_team_list(self):
        self.assertEqual(self.slater["Player"], "Billy Slater")
        self.assertEqual(self.slater["Player ID"], 500608)
        self.assertEqual(self.slater["Position"], "Fullback")
        self.assertEqual(self.slater["Opponent"], "Cowboys")
        self.assertEqual(self.slater["Stage"], "grand-final")

    def test_stats_written_like_the_page(self):
        self.assertEqual(self.slater["Mins Played"], "80:00")
        self.assertEqual(self.slater["Tackle Efficiency"], "66.67%")
        self.assertEqual(self.slater["Tries"], 1)
        self.assertEqual(self.slater["Total Points"], 51)  # fantasy points
        self.assertEqual(self.slater["Stint Two"], "-")    # missing in the JSON

    def test_away_side(self):
        self.assertEqual(self.away.iloc[0]["Player"], "Lachlan Coote")


class TeamFrameTests(unittest.TestCase):
    def setUp(self):
        self.df = team_frame(MATCH, "2017", "30")

    def test_score_and_result(self):
        self.assertEqual(self.df["SCORE"].tolist(), [34, 6])
        self.assertEqual(self.df["RESULT"].tolist(), ["WIN", "LOSS"])

    def test_scoring_summary(self):
        self.assertEqual(self.df["CONVERSIONS"].tolist(), ["5/6", "1/1"])
        self.assertEqual(self.df["HALF TIME"].tolist(), [18, 0])
        self.assertEqual(self.df["SIN BINS"].tolist(), [0, 1])

    def test_group_stats_use_selenium_column_names(self):
        self.assertEqual(self.df["ALL RUN METRES"].tolist(), [1918, 1664])
        self.assertEqual(self.df["TIME IN POSSESSION"].tolist(), ["27:54", "29:14"])
        self.assertEqual(self.df["INTERCHANGES USED"].tolist(), [9, 8])


class FormatTests(unittest.TestCase):
    def test_shots(self):
        self.assertEqual(shots({"made": 0, "attempts": 1}), "0/1")
        self.assertEqual(shots(None), 0)

    def test_team_stat_formats(self):
        self.assertEqual(format_team_stat({"type": "PercentageCombined"}, {"value": 49.0}), "49%")
        self.assertEqual(format_team_stat({"type": "Range", "units": "Seconds"}, {"value": 3.08}), "3.08s")


if __name__ == "__main__":
    unittest.main()
