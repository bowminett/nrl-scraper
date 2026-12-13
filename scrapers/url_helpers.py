"""Helpers for building NRL match-centre URLs."""


def build_match_url(
    home_team: str,
    away_team: str,
    round_num: str,
    year: str,
    round_slug: str | None = None,
) -> str:
    """Build a match URL, optionally using a finals draw slug instead of a round."""
    home_slug = home_team.lower().replace(" ", "-")
    away_slug = away_team.lower().replace(" ", "-")
    draw_slug = round_slug or f"round-{round_num}"
    draw_slug = draw_slug.strip("/")

    return (
        f"https://www.nrl.com/draw/nrl-premiership/{year}/"
        f"{draw_slug}/{home_slug}-v-{away_slug}/"
    )


def match_stage(round_slug: str | None = None, round_title: str | None = None) -> str:
    """
    Which part of the season a match is in: "regular", "finals-week-1",
    "finals-week-2", "finals-week-3" or "grand-final".

    Round numbers can't tell you this: finals start after however many regular
    rounds that season had (the grand final was round 30 in 2017, 24 in 2020
    and 31 in 2025). The names nrl.com gives the rounds are the same every year.

    Prefers the page's own round title ("Grand Final", "Round 5"); falls back
    to the draw slug used to build the URL ("grand-final", None for a normal round).
    """
    name = round_title or round_slug or ""
    slug = "-".join(name.strip().lower().replace("/", " ").split())
    if not slug or slug.startswith("round-"):
        return "regular"
    return slug
