# MKOSZ Basketball Stats Scraper

Scrapes match statistics for the **Férfi NB II. Keleti csoport** (Hungarian Men's 2nd Division - Eastern Group) from [mkosz.hu](https://mkosz.hu). Data is stored in a SQLite database that is automatically updated daily via GitHub Actions.

## Querying the data

Download the database file and upload it to [Claude.ai](https://claude.ai) or [ChatGPT](https://chatgpt.com), then ask questions in plain language.

**Direct download:** [mkosz_basketball.db](https://github.com/ut99zayl/mkosz-scraper/raw/main/mkosz_basketball.db)

### Database schema

**`teams`** — 9 teams in the league

| Column | Description |
|--------|-------------|
| id | Unique team ID |
| name | Team name as shown on mkosz.hu |

**`matches`** — one row per game

| Column | Description |
|--------|-------------|
| mkosz_match_id | Numeric match ID from mkosz.hu |
| round | Round number (forduló) |
| date | Game date (YYYY-MM-DD) |
| time | Tip-off time (HH:MM) |
| home_team_id / away_team_id | References teams table |
| home_score / away_score | Final score |
| home_q1..q5 / away_q1..q5 | Quarter scores (q5 = overtime) |
| venue | Gym/arena name |

**`player_stats`** — one row per player per game

| Column | Description |
|--------|-------------|
| match_id | References matches table |
| team_id | References teams table |
| player_name | Player's full name |
| points | Total points scored (Pont) |
| three_pt_value | Three-pointer sub-value (háromp.) |
| ft_made / ft_attempted | Free throws made / attempted (büntető) |
| is_team_total | 1 for the team total row, 0 for individual players |

### Example questions you can ask the AI

- Ki szerezte a legtöbb pontot az idényben? (Who scored the most points this season?)
- Melyik csapat nyerte a legtöbb meccset? (Which team won the most games?)
- Mi volt a legnagyobb pontkülönbségű meccs? (What was the biggest blowout?)
- Hány meccset nyert a Közgáz hazai pályán? (How many home games did Közgáz win?)

## Running locally

```bash
pip install -r requirements.txt
python -m mkosz_scraper scrape          # scrape new matches
python -m mkosz_scraper scrape --match 125655  # scrape single match
python -m mkosz_scraper status          # show DB stats
```
