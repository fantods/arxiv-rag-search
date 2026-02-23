import sqlite3
import json
import argparse
import logging
import sys
import os

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

FIELDS = [
    "id",
    "submitter",
    "authors",
    "title",
    "comments",
    "categories",
    "abstract",
    "update_date",
]

CREATE_TABLE = """
    CREATE TABLE IF NOT EXISTS papers (
        id TEXT PRIMARY KEY,
        submitter TEXT,
        authors TEXT,
        title TEXT,
        comments TEXT,
        categories TEXT,
        abstract TEXT,
        update_date TEXT
    )
"""

INSERT = """
    INSERT OR REPLACE INTO papers (
        id, submitter, authors, title,
        comments, categories, abstract, update_date
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
"""


def load_arxiv(json_path: str, db_path: str, batch_size: int = 1000) -> None:
    logger.info(f"Loading {json_path} into {db_path}")

    with sqlite3.connect(db_path) as conn:
        conn.execute(CREATE_TABLE)

        batch = []
        total = 0

        try:
            with open(json_path, "r") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue

                    paper = json.loads(line)
                    row = tuple(paper.get(field) for field in FIELDS)
                    batch.append(row)

                    if len(batch) >= batch_size:
                        conn.executemany(INSERT, batch)
                        total += len(batch)
                        batch = []
                        logger.info(f"Inserted {total} rows...")

            if batch:
                conn.executemany(INSERT, batch)
                total += len(batch)

        except FileNotFoundError:
            logger.error(f"File not found: {json_path}")
            sys.exit(1)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON: {e}")
            sys.exit(1)

        conn.commit()
        logger.info(f"Done. Total rows inserted: {total}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Load arXiv JSONL data into SQLite.")
    parser.add_argument("json_path", help="Path to the arXiv JSONL snapshot file")
    parser.add_argument(
        "--db", default="arxiv.db", help="Path to SQLite DB (default: arxiv.db)"
    )
    parser.add_argument(
        "--batch-size", type=int, default=1000, help="Insert batch size (default: 1000)"
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Delete the DB file if it exists before importing",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    if args.reset and os.path.exists(args.db):
        os.remove(args.db)
        logger.info(f"Deleted existing database: {args.db}")
    load_arxiv(args.json_path, args.db, args.batch_size)
