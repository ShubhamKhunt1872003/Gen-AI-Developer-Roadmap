-- ============================================================
-- 01_core.sql  --  write your answers under each question.
-- Rule: write it, run it, then say the one-sentence explanation
-- out loud before moving to the next one.
-- ============================================================


-- Q1. CTE + GROUP BY + HAVING ---------------------------------
-- For every company that has at least 2 applications, show:
--   company name, city, how many applications, and the average
--   expected CTC across only the applications where it is known.
-- Build the per-company numbers in a CTE, then filter and sort
-- highest average first.
-- Think about: does AVG() count the NULL rows? Should COUNT(*)
-- and COUNT(expected_ctc) give the same number here?

-- your answer:
WITH company_applications AS (
    SELECT company_id,
           count(*)            AS total_applications,
           count(expected_ctc) AS known_ctc,
           AVG(expected_ctc)   AS avg_expected_ctc
    FROM applications
    GROUP BY company_id
    HAVING count(*) >= 2
)
SELECT c.name, c.city, ca.total_applications, ca.known_ctc, ca.avg_expected_ctc
FROM company_applications ca
JOIN companies c ON ca.company_id = c.company_id
ORDER BY ca.avg_expected_ctc DESC;

-- AVG() does not count the NULL rows: it divides by COUNT(expected_ctc), not
-- by COUNT(*). So COUNT(*) and COUNT(expected_ctc) do NOT agree here: four
-- applications have a NULL expected_ctc (ids 2, 4, 9, 12), so four of the six
-- companies below show total_applications = 2 with known_ctc = 1 -- their
-- "average" is one row wearing an average's clothes. Printing known_ctc next
-- to the average is what keeps that honest.
-- ORDER BY belongs on the outer query: a CTE is an unordered relation, so
-- sorting inside it is wasted work that the engine is free to ignore.



-- Q2. Pivot with CASE + aggregates ----------------------------
-- One row per source (referral / linkedin / careers_page /
-- recruiter) with these columns:
--   source, total_applications, offers, rejected, still_in_play
-- where "still_in_play" means current_status is applied,
-- screening or interview. Sort by total_applications descending.
-- Think about: why SUM(CASE WHEN ... THEN 1 ELSE 0 END) rather
-- than COUNT(CASE WHEN ...) -- are they the same? (they are, if
-- the ELSE gives NULL -- prove it to yourself)

-- your answer:
select source,
       count(*) as total_applications,
       sum(case when current_status = 'offer' then 1 else 0 end) as offers,
       sum(case when current_status = 'rejected' then 1 else 0 end) as rejected,
       sum(case when current_status in ('applied', 'screening', 'interview') then 1 else 0 end) as still_in_play
from applications
group by source
order by total_applications desc;

-- SUM(CASE WHEN ... THEN 1 ELSE 0 END) counts the number of rows that meet the condition, while COUNT(CASE WHEN ...) counts the number of non-null values returned by the CASE expression. 
-- They are the same if the ELSE clause returns NULL, but they can differ if the ELSE clause returns a non-null value.



-- Q3. Anti-join, three ways + the NOT IN trap -----------------
-- (a) List companies that have NO applications at all, using
--     LEFT JOIN ... WHERE <right side> IS NULL.
-- (b) Same answer using NOT EXISTS.
-- (c) Now the trap: list companies whose industry is NOT one of
--     ('SaaS', 'Fintech'). Write it with NOT IN first, then with
--     a NULL-safe version. Two companies have a NULL industry --
--     explain in one sentence why NOT IN loses them and what you
--     changed to get them back.

-- your answer:

--query (a)
SELECT c.* FROM companies c
LEFT JOIN applications a ON c.company_id = a.company_id
WHERE a.application_id IS NULL;

--query (b)
SELECT c.* FROM companies c
WHERE NOT EXISTS (
    SELECT 1 FROM applications a WHERE a.company_id = c.company_id
);

--query (c) NOT IN trap -- 4 rows: Quanta Health and Terra Logistics vanish
SELECT c.company_id, c.name, c.industry FROM companies c
WHERE c.industry NOT IN ('SaaS', 'Fintech');

--query (c) NULL-safe version -- 6 rows: both of them come back
SELECT c.company_id, c.name, c.industry FROM companies c
WHERE c.industry IS NULL OR c.industry NOT IN ('SaaS', 'Fintech');

--query (c) bonus -- the nastier variant: a NULL *inside the list* -> 0 rows.
-- NOT IN (a, b, NULL) expands to "<> a AND <> b AND <> NULL", and that last
-- term is UNKNOWN for every row, so the AND can never be TRUE for anybody.
-- One NULL in the list silently empties the whole result.
SELECT c.company_id, c.name, c.industry FROM companies c
WHERE c.industry NOT IN ('SaaS', 'Fintech', NULL);


-- NOT IN loses the two NULL-industry companies because NULL compared to
-- anything is UNKNOWN, not FALSE -- and WHERE keeps only rows that are TRUE,
-- so it throws UNKNOWN away exactly like FALSE. I got them back by naming the
-- NULL case myself with "industry IS NULL OR ...", since IS NULL is the only
-- test that returns a real TRUE for a NULL.



-- Q4. Self-join + EXISTS --------------------------------------
-- For each application that ever reached 'interview', show:
--   application_id, company name, role_title,
--   the date it was 'applied', the date it hit 'interview',
--   and the number of days between the two.
-- Join status_history to itself (one copy for 'applied', one for
-- 'interview') and join companies for the name.
-- Day difference: Postgres -> (b.changed_on - a.changed_on)
--                 SQLite   -> julianday(b.changed_on) - julianday(a.changed_on)
-- Then rewrite just the "ever reached interview" filter as an
-- EXISTS subquery over status_history and check you get the same rows.

-- your answer:

-- (1) self-join version: the INNER JOIN to the 'interview' copy IS the filter.
--     No interview row -> no match -> the application drops out.
SELECT a.application_id,
       c.name AS company_name,
       a.role_title,
       sh_applied.changed_on   AS applied_date,
       sh_interview.changed_on AS interview_date,
       CAST(julianday(sh_interview.changed_on) - julianday(sh_applied.changed_on) AS INTEGER) AS days_between
       -- Postgres: (sh_interview.changed_on - sh_applied.changed_on) AS days_between
FROM applications a
JOIN companies c
       ON c.company_id = a.company_id
JOIN status_history sh_applied
       ON sh_applied.application_id = a.application_id
      AND sh_applied.status = 'applied'
JOIN status_history sh_interview
       ON sh_interview.application_id = a.application_id
      AND sh_interview.status = 'interview'
ORDER BY days_between DESC, a.application_id;


-- (2) same rows, but the "ever reached interview" test is an EXISTS subquery.
--     The joins go back to LEFT JOIN (they only fetch the two dates now),
--     and WHERE EXISTS does the filtering on its own.
SELECT a.application_id,
       c.name AS company_name,
       a.role_title,
       sh_applied.changed_on   AS applied_date,
       sh_interview.changed_on AS interview_date,
       CAST(julianday(sh_interview.changed_on) - julianday(sh_applied.changed_on) AS INTEGER) AS days_between
       -- Postgres: (sh_interview.changed_on - sh_applied.changed_on) AS days_between
FROM applications a
JOIN companies c
       ON c.company_id = a.company_id
LEFT JOIN status_history sh_applied
       ON sh_applied.application_id = a.application_id
      AND sh_applied.status = 'applied'
LEFT JOIN status_history sh_interview
       ON sh_interview.application_id = a.application_id
      AND sh_interview.status = 'interview'
WHERE EXISTS (
          SELECT 1
          FROM status_history sh
          WHERE sh.application_id = a.application_id
            AND sh.status = 'interview'
      )
ORDER BY days_between DESC, a.application_id;


-- Both return the same 5 rows (applications 1, 3, 5, 6, 8).
-- The inner join filters by *finding* an interview row and reuses it as data;
-- EXISTS only asks "is there one?" and stops at the first hit.
-- But EXISTS does NOT protect the joins sitting next to it. Query (2) still
-- LEFT JOINs status_history twice to fetch the dates, so an application that
-- logged 'interview' twice comes back twice from BOTH queries -- I tested it
-- by inserting a second 'interview' row for application 1 and got 6 rows
-- either way. EXISTS only keeps duplicates away when it is the ONLY reference
-- to the table, i.e. when you are not also joining it for data.
-- (My first attempt used LEFT JOIN with no filter at all, so all 12 applications
--  came back with NULL interview dates -- the LEFT means "keep it either way".)
-- Note for SQLite: date1 - date2 on TEXT dates silently gives 0
-- ('2026-09-15' casts to 2026), so julianday() is required here.



-- Q5. Deduplication with ROW_NUMBER ---------------------------
-- status_history has a duplicate: the same application logged the
-- same status on the same day twice.
-- (a) Find the duplicate group(s): which (application_id, status,
--     changed_on) appears more than once, and how many times.
-- (b) Using ROW_NUMBER() OVER (PARTITION BY ... ORDER BY ...),
--     return a clean history where each
--     (application_id, status, changed_on) appears exactly once --
--     keep the row with the lowest history_id.
-- (c) Bonus: write the DELETE that would remove only the extra
--     copies. Do NOT run it until you have read it twice.

-- your answer:

-- (a)
SELECT application_id, status, changed_on, COUNT(*) AS duplicate_count
FROM status_history
GROUP BY application_id, status, changed_on
HAVING COUNT(*) > 1;

-- (b)
WITH ranked_history AS (
    SELECT *,
           ROW_NUMBER() OVER (PARTITION BY application_id, status, changed_on ORDER BY history_id) AS rn
    FROM status_history
)
SELECT history_id, application_id, status, changed_on
FROM ranked_history
WHERE rn = 1
ORDER BY application_id, changed_on;

-- (c) Read twice before running. Safe here only because sqlpad rebuilds the
-- database in memory on every start -- against a real table this is one-way.
-- (b)'s ranked_history is already gone by the time this statement runs: a
-- CTE's scope is a SINGLE statement, so the DELETE needs its own WITH. It
-- selects only history_id and rn, because nothing else informs the decision.
WITH ranked_history AS (
    SELECT history_id,
           ROW_NUMBER() OVER (PARTITION BY application_id, status, changed_on
                              ORDER BY history_id) AS rn
    FROM status_history
)
DELETE FROM status_history
WHERE history_id IN (
    SELECT history_id
    FROM ranked_history
    WHERE rn > 1
);




-- ============================================================
-- Sanity check you can run any time (data is intentionally
-- inconsistent): application 4 says current_status = 'ghosted'
-- but status_history never records a 'ghosted' row. Find every
-- application whose current_status does not match its newest
-- status_history row. (free extra rep, no marks)
-- ============================================================
