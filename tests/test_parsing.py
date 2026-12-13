# tests/test_parsing.py
# Offline tests for the parsing helpers (no browser or network needed).
#
# Run from the project root:  python -m unittest discover tests

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from scrapers.match_scraper import parse_row, find_player_id
from scrapers.draw_fetch import fixtures_from_round
from scrapers.url_helpers import match_stage

ROSTER = [
    {"firstName": "Kalani", "lastName": "Leuluai-Going", "number": 15, "playerId": 504144},
    {"firstName": "David", "lastName": "Fifita", "number": 11, "playerId": 506482},
]
META = {"Year": "2026", "Round": "18", "Team": "Panthers", "Opponent": "Rabbitohs", "Match ID": "20261111810"}


class ParseRowTests(unittest.TestCase):
    def test_values_follow_their_header(self):
        headers = ["", "Player", "Number", "Position", "", "Mins Played", "", "Tries"]
        cells = ["", "Kalani\nLeuluai-Going", "15", "Interchange", "", "20:00", "", "1"]
        row = parse_row(headers, cells, "https://example/kalani-going/", META, ROSTER)
        self.assertEqual(row["Player"], "Kalani Leuluai-Going")
        self.assertEqual(row["Player ID"], 504144)
        self.assertEqual(row["Player URL"], "https://example/kalani-going/")
        self.assertEqual(row["Mins Played"], "20:00")
        self.assertEqual(row["Tries"], "1")

    def test_blank_cell_does_not_shift_later_columns(self):
        # The old positional parser dropped the blank "Mins Played" cell,
        # which pushed "1" into Mins Played. By header, it stays put.
        headers = ["Player", "Number", "Mins Played", "Tries"]
        cells = ["David Fifita", "11", "", "1"]
        row = parse_row(headers, cells, None, META, ROSTER)
        self.assertEqual(row["Mins Played"], "")
        self.assertEqual(row["Tries"], "1")

    def test_column_missing_from_older_season_is_none(self):
        headers = ["Player", "Number", "Tries"]  # no "Line Engaged Runs" column
        row = parse_row(headers, ["David Fifita", "11", "2"], None, META, ROSTER)
        self.assertIsNone(row["Line Engaged Runs"])
        self.assertEqual(row["Tries"], "2")

    def test_row_without_name_is_skipped(self):
        self.assertIsNone(parse_row(["Player", "Number"], ["", "1"], None, META, ROSTER))


class FindPlayerIdTests(unittest.TestCase):
    def test_by_number_then_name(self):
        self.assertEqual(find_player_id(ROSTER, "11", "anything"), 506482)
        self.assertEqual(find_player_id(ROSTER, None, "David Fifita"), 506482)
        self.assertIsNone(find_player_id(ROSTER, "99", "Nobody"))


class DrawTests(unittest.TestCase):
    def test_fixture_tuples(self):
        data = {"fixtures": [
            {"type": "Match", "matchMode": "Post",
             "matchCentreUrl": "/draw/nrl-premiership/2025/round-1/rabbitohs-v-dolphins/",
             "homeTeam": {"nickName": "Rabbitohs"}, "awayTeam": {"nickName": "Dolphins"}},
            {"type": "Match", "matchMode": "Pre",  # not played yet: skipped
             "matchCentreUrl": "/draw/nrl-premiership/2025/round-1/a-v-b/",
             "homeTeam": {"nickName": "A"}, "awayTeam": {"nickName": "B"}},
        ]}
        self.assertEqual(fixtures_from_round(data, 2025, 1), [(
            "Rabbitohs", "Dolphins", "1", "2025", None,
            "https://www.nrl.com/draw/nrl-premiership/2025/round-1/rabbitohs-v-dolphins/",
        )])

    def test_finals_slug(self):
        data = {"fixtures": [{"type": "Match", "matchMode": "Post",
            "matchCentreUrl": "/draw/nrl-premiership/2025/grand-final/storm-v-broncos/",
            "homeTeam": {"nickName": "Storm"}, "awayTeam": {"nickName": "Broncos"}}]}
        self.assertEqual(fixtures_from_round(data, 2025, 31)[0][4], "grand-final")



class MatchStageTests(unittest.TestCase):
    def test_regular_rounds(self):
        self.assertEqual(match_stage(None), "regular")
        self.assertEqual(match_stage(None, "Round 5"), "regular")
        self.assertEqual(match_stage("round-12"), "regular")

    def test_finals_from_page_title(self):
        # Same names whatever the round number (GF was round 30 in 2017, 24 in 2020)
        self.assertEqual(match_stage(None, "Finals Week 1"), "finals-week-1")
        self.assertEqual(match_stage(None, "Grand Final"), "grand-final")

    def test_finals_from_draw_slug(self):
        self.assertEqual(match_stage("finals-week-3"), "finals-week-3")
        self.assertEqual(match_stage("grand-final"), "grand-final")

    def test_page_title_wins_over_slug(self):
        self.assertEqual(match_stage("round-30", "Grand Final"), "grand-final")

    def test_parse_row_carries_stage(self):
        row = parse_row(["Player"], ["Kalani Going"], None, {**META, "Stage": "grand-final"}, [])
        self.assertEqual(row["Stage"], "grand-final")

if __name__ == "__main__":
    unittest.main()
