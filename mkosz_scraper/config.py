BASE_URL = "https://mkosz.hu"
LEAGUE_CODE = "hun3k"
SEASON_CODE = "x2526"

LEAGUE_PATH = f"/bajnoksag/{SEASON_CODE}/{LEAGUE_CODE}"
MATRIX_PATH = f"/tabella-matrix/{SEASON_CODE}/{LEAGUE_CODE}"
MATCH_URL_TEMPLATE = f"/merkozes/{SEASON_CODE}/{LEAGUE_CODE}/{LEAGUE_CODE}_{{match_id}}"

DB_PATH = "mkosz_basketball.db"

REQUEST_DELAY = 1.5  # seconds between requests
MAX_RETRIES = 3
RETRY_DELAY = 5  # seconds (base for exponential backoff)
REQUEST_TIMEOUT = 30  # seconds
USER_AGENT = "mkosz-scraper/1.0 (basketball stats research)"

SELECTORS = {
    "round": ".pbp-head-round",
    "date": ".pbp-head-date",
    "home_team": ".pbp-head-name.home",
    "away_team": ".pbp-head-name.away",
    "venue": ".pbp-head-stadium",
    "result_cont": ".pbp-head-result-cont",
    "quarters": ".pbp-head-quarters",
    "stats_table": "table.match_rankings_table",
    "team_box_header": "div.box-table-header",
    "player_name": ".main-chart-name",
}

HUNGARIAN_MONTHS = {
    "január": 1,
    "február": 2,
    "március": 3,
    "április": 4,
    "május": 5,
    "június": 6,
    "július": 7,
    "augusztus": 8,
    "szeptember": 9,
    "október": 10,
    "november": 11,
    "december": 12,
}
