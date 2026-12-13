# config.py
# ── The only file you need to edit ───────────────────────────────────────────

# Match details
HOME_TEAM = "Roosters"
AWAY_TEAM = "Knights"
ROUND_NUM = "31"
# Optional NRL draw path segment for finals (e.g. "finals-week-1" or "grand-final").
# Leave as None for regular-season rounds, which use "round-{ROUND_NUM}".
ROUND_SLUG = None
YEAR = "2026"
# Optional full match URL for single-match scrapes. Leave as None to build it
# from the team, round, and year settings above.
MATCH_URL = "https://www.nrl.com/draw/nrl-premiership/2026/grand-final/game-1/"

# Scraper settings
HEADLESS = True         # True = browser runs in background, False = visible window
WAIT_TIMEOUT = 10       # seconds to wait for page elements
DELAY = 1.5             # seconds between requests when scraping multiple games
JSON_DELAY = 0.5        # seconds between matches with the JSON scraper (no browser)

# Output
OUTPUT_DIR = "data/raw"

# ── Stat headers (do not edit unless NRL.com adds/removes columns) ────────────
STAT_HEADERS = [
    "Number",
    "Position",
    "Mins Played",
    "Points",
    "Tries",
    "Conversions",
    "Conversion Attempts",
    "Penalty Goals",
    "Goal Conversion Rate",
    "1 Point Field Goals",
    "2 Point Field Goals",
    "Total Points",
    "All Runs",
    "All Run Metres",
    "Kick Return Metres",
    "Post Contact Metres",
    "Line Breaks",
    "Line Break Assists",
    "Try Assists",
    "Line Engaged Runs",
    "Tackle Breaks",
    "Hit Ups",
    "Play The Ball",
    "Average Play The Ball Speed",
    "Dummy Half Runs",
    "Dummy Half Run Metres",
    "One on One Steal",
    "Offloads",
    "Dummy Passes",
    "Passes",
    "Receipts",
    "Passes To Run Ratio",
    "Tackle Efficiency",
    "Tackles Made",
    "Missed Tackles",
    "Ineffective Tackles",
    "Intercepts",
    "Kicks Defused",
    "Kicks",
    "Kicking Metres",
    "Forced Drop Outs",
    "Bomb Kicks",
    "Grubbers",
    "40/20",
    "20/40",
    "Cross Field Kicks",
    "Kicked Dead",
    "Errors",
    "Handling Errors",
    "One on One Lost",
    "Penalties",
    "Ruck Infringements",
    "Inside 10 Metres",
    "On Report",
    "Sin Bins",
    "Send Offs",
    "Stint One",
    "Stint Two",
]

TEAM_STAT_DEFAULTS = [
    "TRIES", "SIN BINS", "SEND OFFS", "HALF TIME",
]

TEAM_STAT_SHOTS = ["CONVERSIONS", "1 POINT FIELD GOALS",
    "2 POINT FIELD GOALS", "PENALTY GOALS",]