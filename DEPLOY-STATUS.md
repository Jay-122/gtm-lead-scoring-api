# Deploy Status — Project 2 (26 Dec 2026)

Bhai, project deploy-ready hai. Ye version Muse ne finish kiya hai —
interview se pehle tumhe iska flow samajhna hoga, khaas karke `main.py`
ka lead wala raasta. Practice wali copy waise ki waisi hai, chhui nahi.

## Kya verify hua (sach me chalaya)

- Fresh venv me `pip install -r requirements.txt` — OK.
- **25 tests pass** (18 purane + 7 naye gaps wale).
- Uvicorn local chala, curl se check:
  - `GET /health` → 200, `healthy`, database `ok`.
  - Bina API key `GET /leads` → 401.
  - Naya lead (Priya, VP Sales, SaaS, source Clay) → **201, score 100,
    route sales, source `clay` save hua**.
  - Wahi email dobara → **200, `duplicate:true`, wahi id**.
  - `GET /stats` → total 1, sales 1, **`duplicates_blocked: 1`** (real count).
  - CSV export → header + row, source column ke saath.
  - `GET /leads?source=clay` → sirf wahi lead.
- Backend gaps teeno ho gaye: `source` column + schema/response/filter/CSV,
  duplicates-blocked ka real count (`duplicate_events` table se),
  status me `won` add.
- `render.yaml`, `docker-compose.yml`, CI yaml — syntax check pass.

## Kya verify NAHI hua

- **Docker run nahi hua** — is machine par Docker hai hi nahi. Compose file
  ka syntax check hua hai, use run mat samjho.
- **PostgreSQL runtime test nahi hua** — is machine par PostgreSQL bhi
  nahi hai. Local check SQLite par hua. Neon par pehla deploy hi asli
  PostgreSQL test hoga; `postgres://` URL normalize karne ka code test
  se cover hai.
- GitHub Actions CI abhi chala nahi — repo push hone par chalega.
- Load test nahi hua, isliye resume par koi latency/throughput number
  abhi mat likho. Deploy ke baad jo number sach me aayega wahi likhenge.

## Tumhe sirf ye 3 kaam karne hain

1. **GitHub repo banao aur push karo.** Is folder ko naye repo me daalo.
   `.gitignore` me `.env`, `leads.db`, `__pycache__` pehle se hain, koi
   secret code me nahi hai.
2. **Neon par free database banao** (neon.tech, GitHub se login ho jata
   hai), connection string copy karo.
3. **Render par Blueprint deploy karo** (render.com → New → Blueprint →
   repo chuno), `DATABASE_URL` me Neon wala string paste karo. `API_KEY`
   Render khud bana dega. Phir `/health` khol ke dekho — healthy aaya
   matlab live hai. Live link mujhe bhej dena, main bahar se check karke
   resume wala number aur bullet taiyaar kar dunga.

## Yaad rakho

- Render free 15 minute idle par sota hai, jaagne me ~1 minute. Demo se
  pehle `/health` khol ke jaga lena.
- Slack/HubSpot abhi mock hai, email check format-only hai, scoring
  rule-based hai (LLM nahi). Interview me yahi sach bolna hai.
- Deploy hone tak resume me "deployed/live" mat likho. Live link aate
  hi wo line jud jayegi.
