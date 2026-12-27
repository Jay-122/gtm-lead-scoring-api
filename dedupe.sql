-- ============================================================
-- dedupe.sql - duplicate leads dhoondhna aur saaf karna (PostgreSQL)
-- ============================================================
-- Samjho pehle: API email pe dedupe karta hai, par purana data ya
-- doosre source se aaya data duplicate ho sakta hai. Ye SQL wahi
-- saaf karta hai. Interview me CTE + window function yahi se poochha
-- jata hai, isliye har line samajh ke likho.
--
-- Practice: pehle sirf Query 1 chalao aur output dekho. Query 2
-- (DELETE) tabhi chalana jab Query 1 ka result samajh aa jaye.

-- ------------------------------------------------------------
-- Query 1: duplicates dhoondho (kuch delete nahi hota)
-- ------------------------------------------------------------
-- CTE (WITH ...) ek temporary naam-wali table hai.
-- ROW_NUMBER() har email-group ke andar 1, 2, 3... number deta hai,
-- sabse purani row ko 1 (ORDER BY created_at, id).
-- Jiski row_num > 1 hai, wo duplicate hai.
WITH ranked AS (
    SELECT
        id,
        email,
        name,
        score,
        created_at,
        ROW_NUMBER() OVER (
            PARTITION BY LOWER(email)
            ORDER BY created_at ASC, id ASC
        ) AS row_num
    FROM leads
    WHERE is_deleted = FALSE
)
SELECT id, email, name, score, created_at, row_num
FROM ranked
WHERE row_num > 1
ORDER BY email, row_num;

-- ------------------------------------------------------------
-- Query 2: duplicates delete karo, sabse purani row rakho
-- ------------------------------------------------------------
-- Wahi CTE, bas is baar row_num > 1 wali ids DELETE ho jayengi.
-- PostgreSQL me DELETE ... USING se CTE join hota hai.
-- SAFETY: pehle transaction me chalao, result check karo, phir COMMIT.
--   BEGIN;
--   <neeche wali query>
--   SELECT count(*) FROM leads;  -- number sahi lage to
--   COMMIT;                       -- galat lage to ROLLBACK;
WITH ranked AS (
    SELECT
        id,
        ROW_NUMBER() OVER (
            PARTITION BY LOWER(email)
            ORDER BY created_at ASC, id ASC
        ) AS row_num
    FROM leads
    WHERE is_deleted = FALSE
),
duplicates AS (
    SELECT id FROM ranked WHERE row_num > 1
)
DELETE FROM leads
USING duplicates
WHERE leads.id = duplicates.id;

-- ------------------------------------------------------------
-- Bonus samajh: duplicate dobara na aaye iske liye unique index.
-- API model me email pe unique=True already hai; purani table ho to:
--   CREATE UNIQUE INDEX IF NOT EXISTS uq_leads_email_lower
--       ON leads (LOWER(email)) WHERE is_deleted = FALSE;
-- ------------------------------------------------------------
