-- Q1. Which job applications are moving through the hiring process?
--
-- The applications table has one row per job application.
-- The status_history table records each status change. One application can
-- have several history rows, and application 8 has the same status recorded
-- twice on the same day.
--
-- Answer each part with a separate query. Write your SQL below each prompt.
-- Use status_history.changed_on to put events in date order. If two events
-- have the same date, use history_id to decide which comes first.


-- (a) Remove duplicate status events
-- Find repeated events: rows with the same application_id, status, and
-- changed_on. Return a clean list with only one row for each event. Keep the
-- row with the smallest history_id. Use ROW_NUMBER().

WITH ranked_events AS (
    SELECT *, ROW_NUMBER() OVER (
        PARTITION BY application_id, status, changed_on
        ORDER BY history_id
    ) AS row_num
    FROM status_history
)
SELECT history_id, application_id, status, changed_on
FROM ranked_events
WHERE row_num = 1
ORDER BY application_id, changed_on, history_id;


-- (b) Show what happened before and after each status
-- For every status event, show application_id, changed_on, status, the
-- previous status, and the next status. Use the clean event list from (a).
-- The first event for an application has no previous status, and the last has
-- no next status. Use LAG() and LEAD().

WITH clean_history AS (
    SELECT history_id, application_id, status, changed_on
    FROM (
        SELECT sh.*,
               ROW_NUMBER() OVER (
                   PARTITION BY application_id, status, changed_on
                   ORDER BY history_id
               ) AS row_num
        FROM status_history sh
    ) AS ranked
    WHERE row_num = 1
)
SELECT application_id, changed_on, status,
       LAG(status) OVER (
           PARTITION BY application_id
           ORDER BY changed_on, history_id
       ) AS previous_status,
       LEAD(status) OVER (
           PARTITION BY application_id
           ORDER BY changed_on, history_id
       ) AS next_status
FROM clean_history
ORDER BY application_id, changed_on, history_id;

-- (c) Count events as they happen
-- For every clean status event, show how many events that application has
-- had up to and including that event. Also show how many events are in the
-- current event and the six events immediately before it. Use a running
-- COUNT() and a window frame:
--   ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
-- In a comment, explain why this counts rows rather than days.
-- This counts rows because the frame uses row positions, not date values.
-- The current event and the six preceding events are counted even if their
-- dates are more than seven days apart.
WITH clean_history AS (
    SELECT history_id, application_id, status, changed_on
    FROM (
        SELECT sh.*,
               ROW_NUMBER() OVER (
                   PARTITION BY application_id, status, changed_on
                   ORDER BY history_id
               ) AS row_num
        FROM status_history sh
    ) AS ranked
    WHERE row_num = 1
)
SELECT application_id, changed_on, status,
       COUNT(*) OVER (
           PARTITION BY application_id
           ORDER BY changed_on, history_id
           ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
       ) AS total_events,
       COUNT(*) OVER (
           PARTITION BY application_id
           ORDER BY changed_on, history_id
           ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
       ) AS events_last_7
FROM clean_history
ORDER BY application_id, changed_on, history_id;


-- (d) Compare the number of applications from each source
-- For every source (for example, referral or linkedin), show its total
-- number of applications. Add two columns ranking the sources from most
-- applications to fewest: one with RANK() and one with DENSE_RANK().
-- In a comment, explain why the rank numbers differ when sources tie.
--
-- your answer:
-- RANK() leaves gaps after ties, while DENSE_RANK() does not. Here, the two
-- sources with the most applications tie for first. RANK() gives the next
-- sources rank 3, while DENSE_RANK() gives them rank 2.
SELECT source, COUNT(*) AS total_applications,
       RANK() OVER (ORDER BY COUNT(*) DESC) AS source_rank,
       DENSE_RANK() OVER (ORDER BY COUNT(*) DESC) AS dense_source_rank
FROM applications
GROUP BY source
ORDER BY total_applications DESC;



-- (e) Find the two highest-paid roles at each company
-- Show company name, role title, and expected_ctc for the two applications
-- with the highest known expected_ctc at each company. Ignore applications
-- where expected_ctc is NULL. If two amounts tie, put the smaller
-- application_id first. Use ROW_NUMBER().
--
-- your answer:
WITH ranked_applications AS (
    SELECT c.name AS company_name, a.application_id, a.role_title, a.expected_ctc,
           ROW_NUMBER() OVER (
               PARTITION BY c.company_id
               ORDER BY a.expected_ctc DESC, a.application_id
           ) AS row_num
    FROM applications a
    JOIN companies c ON a.company_id = c.company_id
    WHERE a.expected_ctc IS NOT NULL
)
SELECT application_id, company_name, role_title, expected_ctc
FROM ranked_applications
WHERE row_num <= 2
ORDER BY company_name, row_num;

-- (f) Count how many applications reached each hiring stage
-- For every application source, count how many distinct applications ever
-- had each of these statuses in status_history: applied, screening,
-- interview, and offer. Show one row per source and one count column per
-- status, in that order. Count an application only once per status, even if
-- that status appears more than once in its history.
--
-- your answer:
SELECT a.source,
       COUNT(DISTINCT CASE WHEN sh.status = 'applied' THEN sh.application_id END) AS applied_count,
       COUNT(DISTINCT CASE WHEN sh.status = 'screening' THEN sh.application_id END) AS screening_count,
       COUNT(DISTINCT CASE WHEN sh.status = 'interview' THEN sh.application_id END) AS interview_count,
       COUNT(DISTINCT CASE WHEN sh.status = 'offer' THEN sh.application_id END) AS offer_count
FROM applications a
LEFT JOIN status_history sh ON a.application_id = sh.application_id
GROUP BY a.source
ORDER BY a.source;


-- (g) Keep a status update safe
-- Imagine that when an application changes status, the program must both
-- update applications.current_status and add a row to status_history.
-- Explain:
--   1. Why should both database changes succeed or fail together?
--   2. What could happen if two people update the same application at once?
--   3. Name one way the database or application can prevent that problem.
-- Answer in your own words. Think about transactions, ACID, and lost updates.
--
-- your answer:
-- 1. Put both writes in one transaction so they both commit together or both
--    roll back. This preserves atomicity and keeps the current status in sync
--    with its history.
-- 2. If two people read the same old status and then save different updates,
--    the later write can overwrite the earlier one. That is a lost update.
-- 3. Use optimistic locking: update only when current_status still equals
--    the value that was read, then check that exactly one row was updated.
--    In PostgreSQL, SELECT ... FOR UPDATE inside a transaction is another
--    option. SQLite does not support FOR UPDATE.
-- Run the SQL answers with:
--   python sqlpad.py queries/02_window_functions.sql
-- Part (g) is a written answer, not SQL to run.
