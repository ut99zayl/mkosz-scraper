from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class PlayerStat:
    player_name: str
    player_url: Optional[str]
    points: int
    three_pt_value: int
    ft_made: int
    ft_attempted: int
    is_team_total: bool = False


@dataclass
class MatchData:
    mkosz_match_id: int
    round_number: Optional[int]
    date: str  # ISO format YYYY-MM-DD
    time: Optional[str]
    home_team: str
    away_team: str
    home_score: int
    away_score: int
    quarter_scores: dict = field(default_factory=dict)  # {"home": [q1..q5], "away": [q1..q5]}
    venue: Optional[str] = None
    home_players: list[PlayerStat] = field(default_factory=list)
    away_players: list[PlayerStat] = field(default_factory=list)
