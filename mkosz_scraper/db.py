from __future__ import annotations

import sqlite3
from mkosz_scraper.models import MatchData


SCHEMA = """
CREATE TABLE IF NOT EXISTS teams (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS matches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    mkosz_match_id INTEGER NOT NULL UNIQUE,
    round INTEGER,
    date TEXT NOT NULL,
    time TEXT,
    home_team_id INTEGER NOT NULL REFERENCES teams(id),
    away_team_id INTEGER NOT NULL REFERENCES teams(id),
    home_score INTEGER NOT NULL,
    away_score INTEGER NOT NULL,
    home_q1 INTEGER,
    home_q2 INTEGER,
    home_q3 INTEGER,
    home_q4 INTEGER,
    home_q5 INTEGER,
    away_q1 INTEGER,
    away_q2 INTEGER,
    away_q3 INTEGER,
    away_q4 INTEGER,
    away_q5 INTEGER,
    venue TEXT,
    scraped_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS player_stats (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    match_id INTEGER NOT NULL REFERENCES matches(id),
    team_id INTEGER NOT NULL REFERENCES teams(id),
    player_name TEXT NOT NULL,
    player_mkosz_url TEXT,
    points INTEGER NOT NULL DEFAULT 0,
    three_pt_value INTEGER NOT NULL DEFAULT 0,
    ft_made INTEGER NOT NULL DEFAULT 0,
    ft_attempted INTEGER NOT NULL DEFAULT 0,
    is_team_total BOOLEAN NOT NULL DEFAULT 0,
    UNIQUE(match_id, team_id, player_name)
);

CREATE INDEX IF NOT EXISTS idx_player_stats_match ON player_stats(match_id);
CREATE INDEX IF NOT EXISTS idx_player_stats_team ON player_stats(team_id);
CREATE INDEX IF NOT EXISTS idx_matches_date ON matches(date);
"""


def init_db(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.executescript(SCHEMA)
    conn.commit()
    return conn


def get_existing_match_ids(conn: sqlite3.Connection) -> set[int]:
    cursor = conn.execute("SELECT mkosz_match_id FROM matches")
    return {row[0] for row in cursor.fetchall()}


def get_or_create_team(conn: sqlite3.Connection, name: str) -> int:
    cursor = conn.execute("SELECT id FROM teams WHERE name = ?", (name,))
    row = cursor.fetchone()
    if row:
        return row[0]
    cursor = conn.execute("INSERT INTO teams (name) VALUES (?)", (name,))
    return cursor.lastrowid


def save_match(conn: sqlite3.Connection, match: MatchData) -> None:
    home_qs = match.quarter_scores.get("home", [])
    away_qs = match.quarter_scores.get("away", [])

    with conn:
        home_team_id = get_or_create_team(conn, match.home_team)
        away_team_id = get_or_create_team(conn, match.away_team)

        cursor = conn.execute(
            """INSERT INTO matches (
                mkosz_match_id, round, date, time,
                home_team_id, away_team_id, home_score, away_score,
                home_q1, home_q2, home_q3, home_q4, home_q5,
                away_q1, away_q2, away_q3, away_q4, away_q5,
                venue
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                match.mkosz_match_id,
                match.round_number,
                match.date,
                match.time,
                home_team_id,
                away_team_id,
                match.home_score,
                match.away_score,
                home_qs[0] if len(home_qs) > 0 else None,
                home_qs[1] if len(home_qs) > 1 else None,
                home_qs[2] if len(home_qs) > 2 else None,
                home_qs[3] if len(home_qs) > 3 else None,
                home_qs[4] if len(home_qs) > 4 else None,
                away_qs[0] if len(away_qs) > 0 else None,
                away_qs[1] if len(away_qs) > 1 else None,
                away_qs[2] if len(away_qs) > 2 else None,
                away_qs[3] if len(away_qs) > 3 else None,
                away_qs[4] if len(away_qs) > 4 else None,
                match.venue,
            ),
        )
        match_db_id = cursor.lastrowid

        for player in match.home_players:
            conn.execute(
                """INSERT INTO player_stats (
                    match_id, team_id, player_name, player_mkosz_url,
                    points, three_pt_value, ft_made, ft_attempted, is_team_total
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    match_db_id,
                    home_team_id,
                    player.player_name,
                    player.player_url,
                    player.points,
                    player.three_pt_value,
                    player.ft_made,
                    player.ft_attempted,
                    player.is_team_total,
                ),
            )

        for player in match.away_players:
            conn.execute(
                """INSERT INTO player_stats (
                    match_id, team_id, player_name, player_mkosz_url,
                    points, three_pt_value, ft_made, ft_attempted, is_team_total
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    match_db_id,
                    away_team_id,
                    player.player_name,
                    player.player_url,
                    player.points,
                    player.three_pt_value,
                    player.ft_made,
                    player.ft_attempted,
                    player.is_team_total,
                ),
            )


def get_stats_summary(conn: sqlite3.Connection) -> dict:
    matches = conn.execute("SELECT COUNT(*) FROM matches").fetchone()[0]
    teams = conn.execute("SELECT COUNT(*) FROM teams").fetchone()[0]
    players = conn.execute(
        "SELECT COUNT(*) FROM player_stats WHERE is_team_total = 0"
    ).fetchone()[0]
    return {"matches": matches, "teams": teams, "player_stat_rows": players}
