r"""
Zero-install SQL playground.

Uses Python's bundled sqlite3 (3.25+ has CTEs and window functions),
so there is nothing to install. Schema + seed are reloaded on every
start, so the database is always clean.

    python sqlpad.py                  # interactive shell
    python sqlpad.py queries/01_core.sql   # run a .sql file
    python sqlpad.py -c "SELECT * FROM companies;"

In the shell:
    end a statement with ';' and press Enter to run it
    \t            list tables
    \d <table>    describe a table
    \r            reset the database back to the seed
    \q            quit
"""

import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def build() -> sqlite3.Connection:
    con = sqlite3.connect(":memory:")
    con.execute("PRAGMA foreign_keys = ON;")
    for name in ("schema.sql", "seed.sql"):
        with open(os.path.join(HERE, name), encoding="utf-8") as fh:
            con.executescript(fh.read())
    con.commit()
    return con


def show(cur) -> None:
    if cur.description is None:
        print(f"ok ({cur.rowcount if cur.rowcount >= 0 else 0} rows affected)")
        return
    cols = [d[0] for d in cur.description]
    rows = [["NULL" if v is None else str(v) for v in r] for r in cur.fetchall()]
    width = [max(len(c), *(len(r[i]) for r in rows)) if rows else len(c)
             for i, c in enumerate(cols)]
    line = "-+-".join("-" * w for w in width)
    print(" | ".join(c.ljust(width[i]) for i, c in enumerate(cols)))
    print(line)
    for r in rows:
        print(" | ".join(v.ljust(width[i]) for i, v in enumerate(r)))
    print(f"({len(rows)} row{'' if len(rows) == 1 else 's'})\n")


def run(con: sqlite3.Connection, sql: str) -> None:
    try:
        show(con.execute(sql))
    except sqlite3.Error as exc:
        print(f"!! {type(exc).__name__}: {exc}\n")


def shell(con: sqlite3.Connection) -> None:
    print("sqlite", sqlite3.sqlite_version, "-- tables: companies, applications, "
          "status_history.  \\t tables, \\d <t> describe, \\r reset, \\q quit")
    buf = ""
    while True:
        try:
            line = input("sql> " if not buf else "...> ")
        except (EOFError, KeyboardInterrupt):
            print()
            return
        cmd = line.strip()
        if not buf and cmd in ("\\q", "exit", "quit"):
            return
        if not buf and cmd == "\\r":
            con.close()
            con = build()
            print("database reset to seed\n")
            continue
        if not buf and cmd == "\\t":
            run(con, "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;")
            continue
        if not buf and cmd.startswith("\\d "):
            run(con, f"PRAGMA table_info({cmd[3:].strip()});")
            continue
        buf += line + "\n"
        if ";" in buf:
            run(con, buf)
            buf = ""


def main() -> None:
    con = build()
    args = sys.argv[1:]
    if args and args[0] == "-c":
        run(con, " ".join(args[1:]))
    elif args:
        with open(args[0], encoding="utf-8") as fh:
            body = fh.read()
        for stmt in [s for s in body.split(";") if s.strip() and not all(
                l.strip().startswith("--") or not l.strip() for l in s.splitlines())]:
            print(f"--> {' '.join(stmt.split())[:90]}")
            run(con, stmt + ";")
    else:
        shell(con)


if __name__ == "__main__":
    main()
