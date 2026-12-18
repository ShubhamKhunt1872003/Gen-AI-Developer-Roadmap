-- ============================================================
-- Job application tracker -- 3 tables
-- Portable: runs on PostgreSQL and on SQLite as-is.
-- (IDs are explicit, so no SERIAL / IDENTITY needed.)
-- ============================================================

DROP TABLE IF EXISTS status_history;
DROP TABLE IF EXISTS applications;
DROP TABLE IF EXISTS companies;

-- 1. companies -------------------------------------------------
CREATE TABLE companies (
    company_id   INTEGER PRIMARY KEY,
    name         TEXT    NOT NULL UNIQUE,
    city         TEXT    NOT NULL,
    industry     TEXT,                       -- nullable on purpose
    headcount    INTEGER
);

-- 2. applications ----------------------------------------------
-- current_status is denormalised on purpose, so you can compare it
-- against status_history and spot the disagreement.
CREATE TABLE applications (
    application_id  INTEGER PRIMARY KEY,
    company_id      INTEGER NOT NULL REFERENCES companies(company_id),
    role_title      TEXT    NOT NULL,
    source          TEXT    NOT NULL,        -- referral / linkedin / careers_page / recruiter
    applied_on      DATE    NOT NULL,
    expected_ctc    NUMERIC(10,2),           -- nullable on purpose (NULL trap)
    current_status  TEXT    NOT NULL
        CHECK (current_status IN ('applied','screening','interview','offer','rejected','ghosted'))
);

-- 3. status_history --------------------------------------------
CREATE TABLE status_history (
    history_id      INTEGER PRIMARY KEY,
    application_id  INTEGER NOT NULL REFERENCES applications(application_id),
    status          TEXT    NOT NULL,
    changed_on      DATE    NOT NULL,
    note            TEXT                     -- nullable on purpose
);
