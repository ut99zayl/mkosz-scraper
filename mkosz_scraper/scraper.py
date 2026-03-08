from __future__ import annotations

import logging
import re
import time

import requests
from bs4 import BeautifulSoup

from mkosz_scraper.config import (
    BASE_URL,
    HUNGARIAN_MONTHS,
    LEAGUE_CODE,
    MATCH_URL_TEMPLATE,
    MAX_RETRIES,
    MATRIX_PATH,
    REQUEST_DELAY,
    REQUEST_TIMEOUT,
    RETRY_DELAY,
    SELECTORS,
    USER_AGENT,
)
from mkosz_scraper.models import MatchData, PlayerStat

logger = logging.getLogger(__name__)

_last_request_time = 0.0


def fetch_page(url: str, delay: float = REQUEST_DELAY) -> str:
    global _last_request_time
    elapsed = time.time() - _last_request_time
    if elapsed < delay:
        time.sleep(delay - elapsed)

    headers = {"User-Agent": USER_AGENT}
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = requests.get(url, headers=headers, timeout=REQUEST_TIMEOUT)
            _last_request_time = time.time()
            if resp.status_code == 429:
                retry_after = int(resp.headers.get("Retry-After", RETRY_DELAY * attempt))
                logger.warning("Rate limited, waiting %ds", retry_after)
                time.sleep(retry_after)
                continue
            resp.raise_for_status()
            resp.encoding = "utf-8"
            return resp.text
        except requests.RequestException as e:
            if attempt == MAX_RETRIES:
                raise
            wait = RETRY_DELAY * attempt
            logger.warning("Request failed (attempt %d/%d): %s, retrying in %ds", attempt, MAX_RETRIES, e, wait)
            time.sleep(wait)
    raise RuntimeError("Unreachable")


def get_match_ids() -> list[int]:
    url = BASE_URL + MATRIX_PATH
    logger.info("Fetching result matrix: %s", url)
    html = fetch_page(url)
    soup = BeautifulSoup(html, "lxml")

    pattern = re.compile(rf"/merkozes/[^/]+/{LEAGUE_CODE}/{LEAGUE_CODE}_(\d+)")
    match_ids = set()
    for link in soup.find_all("a", href=pattern):
        m = pattern.search(link["href"])
        if m:
            match_ids.add(int(m.group(1)))

    logger.info("Found %d matches on matrix page", len(match_ids))
    return sorted(match_ids)


def scrape_match(match_id: int) -> MatchData:
    url = BASE_URL + MATCH_URL_TEMPLATE.format(match_id=match_id)
    logger.info("Scraping match %d: %s", match_id, url)
    html = fetch_page(url)
    return parse_match_page(html, match_id)


def parse_match_page(html: str, match_id: int) -> MatchData:
    soup = BeautifulSoup(html, "lxml")

    round_number = _parse_round(soup)
    date, match_time = _parse_date(soup)
    home_team = _get_text(soup, SELECTORS["home_team"])
    away_team = _get_text(soup, SELECTORS["away_team"])
    venue = _get_text(soup, SELECTORS["venue"])
    home_score, away_score = _parse_scores(soup)
    quarter_scores = _parse_quarters(soup)

    home_players, away_players = _parse_all_player_tables(soup)

    return MatchData(
        mkosz_match_id=match_id,
        round_number=round_number,
        date=date,
        time=match_time,
        home_team=home_team,
        away_team=away_team,
        home_score=home_score,
        away_score=away_score,
        quarter_scores=quarter_scores,
        venue=venue,
        home_players=home_players,
        away_players=away_players,
    )


def _get_text(soup: BeautifulSoup, selector: str) -> str | None:
    el = soup.select_one(selector)
    return el.get_text(strip=True) if el else None


def _parse_round(soup: BeautifulSoup) -> int | None:
    text = _get_text(soup, SELECTORS["round"])
    if not text:
        return None
    m = re.search(r"(\d+)", text)
    return int(m.group(1)) if m else None


def _parse_date(soup: BeautifulSoup) -> tuple[str | None, str | None]:
    text = _get_text(soup, SELECTORS["date"])
    if not text:
        return None, None
    # Format: "2026. március 6. | 19:00"
    m = re.match(r"(\d{4})\.\s*(\w+)\s+(\d{1,2})\.\s*\|\s*(\d{1,2}:\d{2})", text)
    if not m:
        logger.warning("Could not parse date: %s", text)
        return None, None
    year = int(m.group(1))
    month_name = m.group(2).lower()
    day = int(m.group(3))
    time_str = m.group(4)
    month = HUNGARIAN_MONTHS.get(month_name)
    if month is None:
        logger.warning("Unknown Hungarian month: %s", month_name)
        return None, time_str
    return f"{year}-{month:02d}-{day:02d}", time_str


def _parse_scores(soup: BeautifulSoup) -> tuple[int, int]:
    text = _get_text(soup, SELECTORS["result_cont"])
    if not text:
        raise ValueError("Could not find score on page")
    # Format: "94 -71" or "94 - 71"
    m = re.search(r"(\d+)\s*[-–]\s*(\d+)", text)
    if not m:
        raise ValueError(f"Could not parse score: {text}")
    return int(m.group(1)), int(m.group(2))


def _parse_quarters(soup: BeautifulSoup) -> dict:
    text = _get_text(soup, SELECTORS["quarters"])
    if not text:
        return {"home": [], "away": []}
    # Format: "(24-19,25-20,26-20,19-12)" or with OT "(24-19,25-20,26-20,19-12,8-5)"
    inner = text.strip("()")
    home_qs = []
    away_qs = []
    for part in inner.split(","):
        m = re.match(r"(\d+)\s*[-–]\s*(\d+)", part.strip())
        if m:
            home_qs.append(int(m.group(1)))
            away_qs.append(int(m.group(2)))
    return {"home": home_qs, "away": away_qs}


def _parse_stat_cell(text: str) -> tuple[int, int]:
    """Parse 'X/Y' format like '29/3' into (29, 3)."""
    text = text.strip()
    if not text or text == "-":
        return 0, 0
    m = re.match(r"(\d+)\s*/\s*(\d+)", text)
    if not m:
        logger.warning("Could not parse stat cell: %s", text)
        return 0, 0
    return int(m.group(1)), int(m.group(2))


def _parse_player_row(row) -> PlayerStat | None:
    cells = row.find_all("td")
    if len(cells) < 4:
        return None

    # Cell 0: empty (was jersey number column, but empty on this site)
    # Cell 1: player name with link
    # Cell 2: Pont/háromp. (points/three-pointers) "29/3"
    # Cell 3: Büntető (free throws) "8/13"
    name_cell = cells[1]
    name_el = name_cell.select_one(".main-chart-name")
    if not name_el:
        return None

    player_name = name_el.get_text(strip=True)
    link = name_cell.find("a")
    player_url = link["href"] if link and link.has_attr("href") else None

    points, three_pt = _parse_stat_cell(cells[2].get_text(strip=True))
    ft_made, ft_attempted = _parse_stat_cell(cells[3].get_text(strip=True))

    return PlayerStat(
        player_name=player_name,
        player_url=player_url,
        points=points,
        three_pt_value=three_pt,
        ft_made=ft_made,
        ft_attempted=ft_attempted,
    )


def _parse_team_total(tfoot) -> PlayerStat | None:
    if not tfoot:
        return None
    cells = tfoot.find_all("th")
    if len(cells) < 4:
        return None
    # cells[0]: empty, cells[1]: "Összesen", cells[2]: points/3pt, cells[3]: FT
    points, three_pt = _parse_stat_cell(cells[2].get_text(strip=True))
    ft_made, ft_attempted = _parse_stat_cell(cells[3].get_text(strip=True))
    return PlayerStat(
        player_name="Összesen",
        player_url=None,
        points=points,
        three_pt_value=three_pt,
        ft_made=ft_made,
        ft_attempted=ft_attempted,
        is_team_total=True,
    )


def _parse_all_player_tables(soup: BeautifulSoup) -> tuple[list[PlayerStat], list[PlayerStat]]:
    tables = soup.select(SELECTORS["stats_table"])
    if len(tables) < 2:
        logger.warning("Expected 2 stats tables, found %d", len(tables))
        return [], []

    home_players = _parse_single_table(tables[0])
    away_players = _parse_single_table(tables[1])
    return home_players, away_players


def _parse_single_table(table) -> list[PlayerStat]:
    players = []
    tbody = table.find("tbody")
    if tbody:
        for row in tbody.find_all("tr"):
            player = _parse_player_row(row)
            if player:
                players.append(player)

    total = _parse_team_total(table.find("tfoot"))
    if total:
        players.append(total)

    return players
