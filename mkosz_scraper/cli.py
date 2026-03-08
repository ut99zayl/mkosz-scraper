import argparse
import logging
import sys

from mkosz_scraper.config import DB_PATH, REQUEST_DELAY
from mkosz_scraper.db import get_existing_match_ids, get_stats_summary, init_db, save_match
from mkosz_scraper.scraper import get_match_ids, scrape_match

logger = logging.getLogger("mkosz_scraper")


def setup_logging(verbose: bool = False, quiet: bool = False) -> None:
    if quiet:
        level = logging.ERROR
    elif verbose:
        level = logging.DEBUG
    else:
        level = logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(message)s",
        datefmt="%H:%M:%S",
    )


def cmd_scrape(args: argparse.Namespace) -> int:
    setup_logging(args.verbose, args.quiet)
    conn = init_db(args.db)

    if args.match:
        match_ids = [args.match]
        logger.info("Scraping single match: %d", args.match)
    else:
        match_ids = get_match_ids()

    if not args.force:
        existing = get_existing_match_ids(conn)
        new_ids = [mid for mid in match_ids if mid not in existing]
        logger.info("Found %d matches total, %d new, %d already in DB", len(match_ids), len(new_ids), len(existing))
    else:
        new_ids = match_ids
        logger.info("Force mode: scraping all %d matches", len(new_ids))

    if args.dry_run:
        for mid in new_ids:
            logger.info("[DRY RUN] Would scrape match %d", mid)
        logger.info("[DRY RUN] %d matches would be scraped", len(new_ids))
        conn.close()
        return 0

    saved = 0
    errors = 0
    for i, mid in enumerate(new_ids, 1):
        try:
            logger.info("[%d/%d] Scraping match %d", i, len(new_ids), mid)
            match_data = scrape_match(mid)
            save_match(conn, match_data)
            saved += 1
            logger.info(
                "Saved: %s %d - %d %s",
                match_data.home_team,
                match_data.home_score,
                match_data.away_score,
                match_data.away_team,
            )
        except Exception:
            errors += 1
            logger.exception("Failed to scrape match %d", mid)

    logger.info("Done: %d/%d saved, %d errors", saved, len(new_ids), errors)
    conn.close()

    if errors == len(new_ids) and new_ids:
        return 2
    if errors > 0:
        return 1
    return 0


def cmd_status(args: argparse.Namespace) -> None:
    setup_logging()
    conn = init_db(args.db)
    summary = get_stats_summary(conn)
    conn.close()
    print(f"Matches: {summary['matches']}")
    print(f"Teams: {summary['teams']}")
    print(f"Player stat rows: {summary['player_stat_rows']}")


def main() -> None:
    parser = argparse.ArgumentParser(description="MKOSZ Basketball Stats Scraper")
    subparsers = parser.add_subparsers(dest="command", required=True)

    scrape_p = subparsers.add_parser("scrape", help="Scrape match data from mkosz.hu")
    scrape_p.add_argument("--db", default=DB_PATH, help="Path to SQLite database")
    scrape_p.add_argument("--force", action="store_true", help="Re-scrape all matches")
    scrape_p.add_argument("--match", type=int, help="Scrape a single match by numeric ID")
    scrape_p.add_argument("--dry-run", action="store_true", help="Show what would be scraped")
    scrape_p.add_argument("--delay", type=float, default=REQUEST_DELAY, help="Delay between requests in seconds")
    scrape_p.add_argument("--verbose", action="store_true", help="Debug logging")
    scrape_p.add_argument("--quiet", action="store_true", help="Only log errors")

    status_p = subparsers.add_parser("status", help="Show database statistics")
    status_p.add_argument("--db", default=DB_PATH, help="Path to SQLite database")

    args = parser.parse_args()

    if args.command == "scrape":
        sys.exit(cmd_scrape(args))
    elif args.command == "status":
        cmd_status(args)
