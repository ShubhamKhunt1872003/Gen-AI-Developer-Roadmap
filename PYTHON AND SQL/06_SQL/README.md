# 06_SQL — core SQL practice

Three tables, seeded data, five questions. Nothing to install.

```
06_SQL/
  schema.sql              3 tables, runs on PostgreSQL and SQLite unchanged
  seed.sql                8 companies, 12 applications, 30 status rows
  sqlpad.py               zero-install runner (Python's bundled sqlite3)
  queries/01_core.sql     the 5 questions -- write your answers here
```

## How to practise

```bash
cd 06_SQL
python sqlpad.py                       # interactive shell
python sqlpad.py -c "SELECT * FROM companies;"   # one-off query
python sqlpad.py queries/01_core.sql   # run every statement in the file
```

In the shell, end a statement with `;` and hit Enter. `\t` lists tables,
`\d applications` describes one, `\r` resets to the seed, `\q` quits.
The database lives in memory and is rebuilt from `schema.sql` + `seed.sql`
on every start, so you can never wreck it — experiment freely.

The loop that actually teaches: open `queries/01_core.sql`, write a query
under a question, paste it into `sqlpad.py`, read the error or the rows,
fix it, then **say the one-sentence explanation out loud** before moving on.
Keep the answers in the file and commit them — the file is the evidence
you did the reps.

## Data model

```
companies (company_id PK, name UNIQUE, city, industry NULL, headcount)
    |
    | 1..N
applications (application_id PK, company_id FK, role_title, source,
              applied_on, expected_ctc NULL, current_status CHECK)
    |
    | 1..N
status_history (history_id PK, application_id FK, status, changed_on, note NULL)
```

Traps planted on purpose, so the NULL and dedup questions actually bite:

| what | where |
| --- | --- |
| companies with zero applications | Skyward AI, Terra Logistics (anti-join) |
| `NULL` industry | Quanta Health, Terra Logistics (`NOT IN` trap) |
| `NULL` expected_ctc | applications 2, 4, 9, 12 (`AVG` vs `COUNT`, `COALESCE`) |
| status logged twice, same day | application 8, `screening` on 2026-09-30 (`ROW_NUMBER`) |
| `current_status` disagrees with history | application 4 says `ghosted`, history never says it |

`applications.current_status` is denormalised on purpose — that redundancy
is the normalization talking point: the newest `status_history` row is the
real source of truth, and the copy has already drifted.

## Moving to real PostgreSQL later

`schema.sql` and `seed.sql` run on Postgres as-is (explicit IDs, no `SERIAL`).
When you want the real thing without installing it, open a free browser
Postgres (Neon, Supabase, or db-fiddle), paste both files into the SQL
editor, and re-run your answers there. Only two things in these questions
differ by dialect:

| | SQLite | PostgreSQL |
| --- | --- | --- |
| days between dates | `julianday(b) - julianday(a)` | `b - a` |
| string concat | `||` (same) | `||` |

Everything else in the checklist — CTEs, `CASE` pivots, `EXISTS`,
anti-joins, `ROW_NUMBER`, `COALESCE`, `HAVING` — is identical in both.
