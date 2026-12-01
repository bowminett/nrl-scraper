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
