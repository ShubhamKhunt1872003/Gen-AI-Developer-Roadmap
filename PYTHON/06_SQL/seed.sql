-- ============================================================
-- Seed data. 8 companies, 12 applications, 30 status rows.
-- Traps planted on purpose:
--   * companies 7 and 8 have NO applications      -> anti-join
--   * companies 5 and 8 have NULL industry        -> NULL / COALESCE / NOT IN trap
--   * applications 2, 4, 9, 12 have NULL expected_ctc
--   * application 4 says 'ghosted' but history never records it
--   * application 8 has the SAME status twice     -> ROW_NUMBER dedup
-- ============================================================

INSERT INTO companies (company_id, name, city, industry, headcount) VALUES
  (1, 'Nimbus Labs',       'Bengaluru', 'SaaS',    120),
  (2, 'Vertex Analytics',  'Pune',      'Data',     60),
  (3, 'Orbit Fintech',     'Mumbai',    'Fintech', 900),
  (4, 'Pixel Forge',       'Bengaluru', 'Gaming',   45),
  (5, 'Quanta Health',     'Hyderabad',  NULL,     300),
  (6, 'Riverstone Retail', 'Ahmedabad', 'Retail', 1500),
  (7, 'Skyward AI',        'Bengaluru', 'AI',       25),
  (8, 'Terra Logistics',   'Surat',      NULL,     400);

INSERT INTO applications
  (application_id, company_id, role_title, source, applied_on, expected_ctc, current_status) VALUES
  ( 1, 1, 'Backend Engineer',        'referral',     '2026-09-02', 1800000.00, 'offer'),
  ( 2, 1, 'Platform Engineer',       'linkedin',     '2026-09-20',       NULL, 'rejected'),
  ( 3, 2, 'Data Engineer',           'careers_page', '2026-09-05', 1500000.00, 'interview'),
  ( 4, 2, 'Analytics Engineer',      'linkedin',     '2026-10-01',       NULL, 'ghosted'),
  ( 5, 3, 'Senior Backend Engineer', 'recruiter',    '2026-09-12', 2400000.00, 'rejected'),
  ( 6, 3, 'AI Engineer',             'referral',     '2026-10-10', 2200000.00, 'interview'),
  ( 7, 4, 'Gameplay Engineer',       'linkedin',     '2026-10-15', 1200000.00, 'applied'),
  ( 8, 5, 'ML Engineer',             'referral',     '2026-09-25', 2000000.00, 'offer'),
  ( 9, 5, 'Backend Engineer',        'careers_page', '2026-11-02',       NULL, 'screening'),
  (10, 6, 'Data Engineer',           'linkedin',     '2026-11-05', 1400000.00, 'rejected'),
  (11, 6, 'Backend Engineer',        'recruiter',    '2026-11-18', 1600000.00, 'applied'),
  (12, 4, 'Backend Engineer',        'referral',     '2026-12-01',       NULL, 'screening');

INSERT INTO status_history (history_id, application_id, status, changed_on, note) VALUES
  ( 1,  1, 'applied',   '2026-09-02', NULL),
  ( 2,  1, 'screening', '2026-09-08', 'recruiter call, 20 min'),
  ( 3,  1, 'interview', '2026-09-15', 'system design round'),
  ( 4,  1, 'offer',     '2026-09-29', 'verbal offer'),
  ( 5,  2, 'applied',   '2026-09-20', NULL),
  ( 6,  2, 'rejected',  '2026-09-26', 'assignment not submitted in time'),
  ( 7,  3, 'applied',   '2026-09-05', NULL),
  ( 8,  3, 'screening', '2026-09-11', NULL),
  ( 9,  3, 'interview', '2026-09-22', 'SQL round'),
  (10,  4, 'applied',   '2026-10-01', NULL),
  (11,  5, 'applied',   '2026-09-12', NULL),
  (12,  5, 'screening', '2026-09-15', NULL),
  (13,  5, 'interview', '2026-09-24', 'two rounds same day'),
  (14,  5, 'rejected',  '2026-10-02', 'went with internal candidate'),
  (15,  6, 'applied',   '2026-10-10', NULL),
  (16,  6, 'screening', '2026-10-18', NULL),
  (17,  6, 'interview', '2026-10-30', 'RAG system deep dive'),
  (18,  7, 'applied',   '2026-10-15', NULL),
  (19,  8, 'applied',   '2026-09-25', NULL),
  (20,  8, 'screening', '2026-09-30', 'HR screen'),
  (21,  8, 'screening', '2026-09-30', NULL),
  (22,  8, 'interview', '2026-10-07', 'ML case study'),
  (23,  8, 'offer',     '2026-10-20', 'offer letter mailed'),
  (24,  9, 'applied',   '2026-11-02', NULL),
  (25,  9, 'screening', '2026-11-09', NULL),
  (26, 10, 'applied',   '2026-11-05', NULL),
  (27, 10, 'rejected',  '2026-11-12', 'role put on hold'),
  (28, 11, 'applied',   '2026-11-18', NULL),
  (29, 12, 'applied',   '2026-12-01', NULL),
  (30, 12, 'screening', '2026-12-09', 'take-home sent');
