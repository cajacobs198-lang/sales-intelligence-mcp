"""Build a versioned SQLite FTS5 database from the demo, JSONL, or SalesTranscriptQA."""
import argparse
import hashlib
import http.client
import json
import re
import sqlite3
import tempfile
from contextlib import closing
from datetime import date
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
DEMO = ROOT / "demo" / "calls.jsonl"
DEMO_WIKI = ROOT / "demo" / "wiki"
APPLICATION_ID = 0x53414C45
SCHEMA_VERSION = 2
SUPPORTED_SCHEMA_VERSIONS = (1, SCHEMA_VERSION)
DOMAINS = ("b2b", "b2c")
REVISION = "183bd79178a3555351d25400225001a9b27ecc2f"
SOURCE = "https://huggingface.co/datasets/EndgameLabs/SalesTranscriptQA"
ARCHIVES = {
    "b2b": (4033, "6e9d2b6ea5d275d7d4a10cc03a00c4d478b75d63ee846a650ff432cb7cf9e12d"),
    "b2c": (6796, "63f7f972d83b1c9371ee7c47d87532701785a8cb6fdbec2b54ee993e5268dcc0"),
}
SCHEMA = f"""
PRAGMA application_id = {APPLICATION_ID};
PRAGMA user_version = {SCHEMA_VERSION};
CREATE TABLE provenance (id INTEGER PRIMARY KEY CHECK (id = 1), document TEXT NOT NULL);
CREATE TABLE calls (
    id TEXT NOT NULL PRIMARY KEY, domain TEXT NOT NULL CHECK (domain IN ('b2b', 'b2c')),
    call_date TEXT, account TEXT, opportunity TEXT, source_file TEXT NOT NULL
);
CREATE TABLE lines (
    id INTEGER PRIMARY KEY, call_id TEXT NOT NULL REFERENCES calls(id),
    line INTEGER NOT NULL, text TEXT NOT NULL
);
CREATE UNIQUE INDEX call_lines ON lines(call_id, line);
CREATE VIRTUAL TABLE line_search USING fts5(
    text, content='lines', content_rowid='id', tokenize='porter unicode61'
);
CREATE TABLE wiki_pages (
    path TEXT NOT NULL PRIMARY KEY, title TEXT NOT NULL, markdown TEXT NOT NULL,
    sha256 TEXT NOT NULL
);
CREATE TABLE wiki_lines (
    id INTEGER PRIMARY KEY, path TEXT NOT NULL REFERENCES wiki_pages(path),
    line INTEGER NOT NULL, text TEXT NOT NULL
);
CREATE UNIQUE INDEX wiki_page_lines ON wiki_lines(path, line);
CREATE VIRTUAL TABLE wiki_search USING fts5(
    text, content='wiki_lines', content_rowid='id', tokenize='porter unicode61'
);
"""
HEADER_KEYS = {"call_id", "domain", "created_at", "account_name", "opportunity_name"}
MAX_LINE_LENGTH = 4000
MAX_TRANSCRIPT_LENGTH = 500_000
MAX_ARCHIVE_SIZE = 20_000_000
MAX_WIKI_BYTES = 256_000


def read_archive(domain, archive_dir):
    filename = f"{domain}-markdown.zip"
    if archive_dir:
        with (archive_dir / filename).open("rb") as stream:
            return stream.read(MAX_ARCHIVE_SIZE + 1)
    for attempt in range(4):
        try:
            url = f"{SOURCE}/resolve/{REVISION}/{filename}?download=true&attempt={attempt}"
            with urlopen(url, timeout=30) as response:
                return response.read(MAX_ARCHIVE_SIZE + 1)
        except (OSError, http.client.HTTPException):
            if attempt == 3:
                raise


def add_call(db, record, source_file):
    if not isinstance(record, dict):
        raise ValueError("Expected a JSON object")
    call_id = record.get("id")
    domain = record.get("domain")
    transcript = record.get("transcript")
    if not isinstance(call_id, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,100}", call_id):
        raise ValueError("Invalid call ID")
    if domain not in DOMAINS:
        raise ValueError("Domain must be b2b or b2c")
    if not isinstance(transcript, str) or len(transcript) > MAX_TRANSCRIPT_LENGTH:
        raise ValueError("Expected a transcript string of at most 500,000 characters")
    rows = [(call_id, line, text) for line, text in enumerate(transcript.splitlines(), 1)
            if text.strip()]
    if not rows or any(len(text) > MAX_LINE_LENGTH or "\x00" in text for _, _, text in rows):
        raise ValueError("Expected nonempty transcript lines of at most 4,000 characters")
    call_date = record.get("call_date")
    if call_date is not None:
        if not isinstance(call_date, str) or date.fromisoformat(call_date).isoformat() != call_date:
            raise ValueError("Expected call_date in YYYY-MM-DD format")
    account = record.get("account")
    opportunity = record.get("opportunity")
    for value in (account, opportunity):
        if value is not None and (not isinstance(value, str) or len(value) > 500):
            raise ValueError("Account and opportunity must be strings of at most 500 characters")
    db.execute("INSERT INTO calls VALUES (?, ?, ?, ?, ?, ?)",
               (call_id, domain, call_date, account, opportunity, source_file))
    db.executemany("INSERT INTO lines(call_id, line, text) VALUES (?, ?, ?)", rows)


def import_jsonl(db, path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        line = 0
        while raw := stream.readline(8 * MAX_TRANSCRIPT_LENGTH + 1):
            line += 1
            digest.update(raw)
            if len(raw) > 8 * MAX_TRANSCRIPT_LENGTH:
                raise ValueError(f"{path.name}:{line}: JSONL record exceeds size limit")
            if not raw.strip():
                continue
            try:
                add_call(db, json.loads(raw.decode("utf-8")), f"{path.name}:{line}")
            except (ValueError, sqlite3.IntegrityError) as error:
                raise ValueError(f"{path.name}:{line}: {error}") from error
    return digest.hexdigest()


def markdown_record(raw, domain, call_id):
    if not raw.startswith("---\n"):
        raise ValueError("Expected a Markdown front matter opener")
    header, divider, transcript = raw[4:].partition("\n---\n")
    if not divider:
        raise ValueError("Expected a Markdown front matter closer")
    fields = {}
    for row in header.splitlines():
        key, _, value = row.partition(": ")
        if key in HEADER_KEYS:
            if value.startswith("'") and value.endswith("'"):
                fields[key] = value[1:-1].replace("''", "'")
            elif value.startswith('"') and value.endswith('"'):
                fields[key] = json.loads(value)
            else:
                fields[key] = None if value == "null" else value
    if fields.get("call_id") != call_id or fields.get("domain") != domain:
        raise ValueError("Unexpected call ID or domain in front matter")
    return {
        "id": call_id, "domain": domain, "transcript": transcript,
        "call_date": (fields.get("created_at") or "")[:10] or None,
        "account": fields.get("account_name"), "opportunity": fields.get("opportunity_name"),
    }


def import_archives(db, archive_dir):
    for domain, (expected_count, expected_sha) in ARCHIVES.items():
        data = read_archive(domain, archive_dir)
        if len(data) > MAX_ARCHIVE_SIZE or hashlib.sha256(data).hexdigest() != expected_sha:
            raise ValueError(f"Size or checksum mismatch for {domain} archive")
        count = 0
        with ZipFile(BytesIO(data)) as archive:
            for name in archive.namelist():
                if not name.startswith(domain + "/") or not name.endswith(".md"):
                    continue
                try:
                    raw = archive.read(name).decode("utf-8")
                    record = markdown_record(raw, domain, f"{domain}:{Path(name).stem}")
                    add_call(db, record, name)
                except (ValueError, sqlite3.IntegrityError) as error:
                    raise ValueError(f"{name}: {error}") from error
                count += 1
        if count != expected_count:
            raise ValueError(f"Expected {expected_count} {domain} calls, got {count}")
    return {
        "name": "SalesTranscriptQA",
        "attribution": "Endgame Labs, derived from Salesforce AI Research CRMArena-Pro",
        "source": SOURCE, "revision": REVISION, "license": "CC BY-NC 4.0", "synthetic": True,
        "archive_sha256": {domain: metadata[1] for domain, metadata in ARCHIVES.items()},
    }


def import_wiki(db, directory):
    """Index UTF-8 Markdown by relative path while keeping each original page."""
    if not directory.is_dir():
        raise ValueError(f"Wiki directory does not exist: {directory}")
    count = 0
    for path in sorted(directory.rglob("*")):
        relative = path.relative_to(directory)
        if (any(part.startswith(".") for part in relative.parts)
                or path.suffix.lower() != ".md" or path.is_symlink() or not path.is_file()):
            continue
        key = relative.as_posix()
        if len(key) > 500:
            raise ValueError(f"Wiki page path exceeds 500 characters: {key}")
        with path.open("rb") as stream:
            raw = stream.read(MAX_WIKI_BYTES + 1)
        if len(raw) > MAX_WIKI_BYTES:
            raise ValueError(f"{key}: Markdown page exceeds {MAX_WIKI_BYTES:,} bytes")
        try:
            markdown = raw.decode("utf-8-sig")
        except UnicodeError as error:
            raise ValueError(f"{key}: expected UTF-8 Markdown") from error
        lines = markdown.splitlines()
        if not markdown.strip() or "\x00" in markdown:
            raise ValueError(f"{key}: expected nonempty Markdown without NUL characters")
        title = next((line[2:].strip() for line in lines if line.startswith("# ") and line[2:].strip()),
                     path.stem)
        if any(len(line) > MAX_LINE_LENGTH for line in lines):
            raise ValueError(f"{key}: Markdown lines must be at most {MAX_LINE_LENGTH:,} characters")
        db.execute("INSERT INTO wiki_pages VALUES (?, ?, ?, ?)",
                   (key, title, markdown, hashlib.sha256(raw).hexdigest()))
        db.executemany(
            "INSERT INTO wiki_lines(path, line, text) VALUES (?, ?, ?)",
            ((key, number, line) for number, line in enumerate(lines, 1) if line.strip()),
        )
        count += 1
    return count


def build(target, *, jsonl=None, demo=False, archive_dir=None, synthetic=False, wiki_dir=None):
    target = target.absolute()
    if target.resolve() in {DEMO.resolve(), jsonl.resolve() if jsonl else None}:
        raise ValueError("The output database must differ from the input dataset")
    if target.exists():
        with target.open("rb") as existing:
            if existing.read(16) != b"SQLite format 3\x00":
                raise ValueError("The output path already contains a file other than SQLite")
        with closing(sqlite3.connect(target.as_uri() + "?mode=ro", uri=True)) as current:
            app_id = current.execute("PRAGMA application_id").fetchone()[0]
            version = current.execute("PRAGMA user_version").fetchone()[0]
            if app_id != APPLICATION_ID or version not in SUPPORTED_SCHEMA_VERSIONS:
                raise ValueError("Refusing to replace an unrelated or unsupported SQLite database")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        staging = Path(temp) / "index.sqlite3"
        with closing(sqlite3.connect(staging)) as db, db:
            db.execute("PRAGMA foreign_keys = ON")
            db.executescript(SCHEMA)
            if demo or jsonl is not None:
                path = DEMO if demo else jsonl
                digest = import_jsonl(db, path)
                provenance = {
                    "name": "Original portfolio demo" if demo else path.name,
                    "sha256": digest, "synthetic": True if demo or synthetic else None,
                    "license": "MIT" if demo else None,
                }
            else:
                provenance = import_archives(db, archive_dir)
            calls = db.execute("SELECT count(*) FROM calls").fetchone()[0]
            if not calls:
                raise ValueError("The corpus must contain at least one call")
            wiki_source = wiki_dir if wiki_dir is not None else DEMO_WIKI if demo else None
            pages = import_wiki(db, wiki_source) if wiki_source is not None else 0
            db.execute("INSERT INTO provenance VALUES (1, ?)", (json.dumps(provenance),))
            db.execute("INSERT INTO line_search(line_search) VALUES ('rebuild')")
            db.execute("INSERT INTO line_search(line_search) VALUES ('optimize')")
            db.execute("INSERT INTO line_search(line_search, rank) VALUES ('integrity-check', 1)")
            db.execute("INSERT INTO wiki_search(wiki_search) VALUES ('rebuild')")
            db.execute("INSERT INTO wiki_search(wiki_search) VALUES ('optimize')")
            db.execute("INSERT INTO wiki_search(wiki_search, rank) VALUES ('integrity-check', 1)")
            lines = db.execute("SELECT count(*) FROM lines").fetchone()[0]
        staging.replace(target)
    print(f"Indexed {calls:,} transcripts with {lines:,} transcript lines and {pages:,} wiki pages in {target}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=(Path.cwd() if __package__ else ROOT) / "sales.sqlite3")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="Build the original sample dataset")
    source.add_argument("--jsonl", type=Path, help="Import a JSON Lines transcript file")
    source.add_argument("--sales-transcript-qa", action="store_true", help="Download the pinned archive")
    source.add_argument("--archive-dir", type=Path, help="Read the two pinned archive ZIP files locally")
    parser.add_argument("--wiki-dir", type=Path, help="Index UTF-8 Markdown pages alongside the transcripts")
    parser.add_argument("--synthetic", action="store_true", help="Mark imported JSONL as synthetic")
    args = parser.parse_args()
    if args.synthetic and not args.jsonl:
        parser.error("--synthetic is only valid with --jsonl")
    try:
        build(args.db, jsonl=args.jsonl, demo=args.demo, archive_dir=args.archive_dir,
              synthetic=args.synthetic, wiki_dir=args.wiki_dir)
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.exit(1, f"Index build failed: {error}\n")


if __name__ == "__main__":
    main()
