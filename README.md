# GTM Lead Scoring & Routing API

Lead kahin se bhi aaye — Clay, website form, Apollo — ek hi darwaze se
andar aata hai. API use jaanchti hai, duplicate rokti hai, ICP score deti
hai (wajah ke saath), aur sahi jagah bhejti hai: garam lead sales ko,
baaki nurture me.

**Stack:** Python 3.12 · FastAPI · SQLAlchemy 2.0 · Pydantic v2 ·
PostgreSQL (production) / SQLite (local) · Docker · pytest

## Architecture

```
Clay / Website Form / Apollo
        |  POST /webhooks/lead
        v
Middleware (chaukidar)   har request ko ID, latency log,
        |                120/min se zyada = 429
        v
schemas.py (gate guard)  galat data = 422, email saaf + lowercase
        |
        v
main.py (manager)        idempotency-key check -> email dedupe
        |
        +--> scoring.py (judge)        0-100 score, breakdown + reasons
        |                              70+ = sales, neeche = nurture
        +--> notifications.py (khabri) background me Slack/HubSpot hook
        v
SQLAlchemy engine + pool -> PostgreSQL (Neon) / SQLite (local)
```

Har roka gaya duplicate `duplicate_events` table me likha jata hai, isliye
`/stats` ka `duplicates_blocked` real count hai, andaza nahi.

## Endpoints

| Method | Path | Kaam |
|---|---|---|
| GET | `/health` | Server + database zinda hai? (public) |
| POST | `/webhooks/lead` | Lead andar: jaanch, dedupe, score, route, save. Naya = 201, duplicate = 200 `duplicate:true` |
| GET | `/leads` | List, pagination + filter: `route`, `status`, `source`, `min_score` |
| GET | `/leads/{id}` | Ek lead |
| PATCH | `/leads/{id}/status` | Status badlo: new/contacted/qualified/disqualified/nurture/won |
| DELETE | `/leads/{id}` | Soft delete (row audit ke liye rehti hai) |
| GET | `/stats` | total, sales, nurture, average score, duplicates_blocked |
| GET | `/leads/export.csv` | Poori list CSV me |

`API_KEY` set ho to `/health` chhod ke har endpoint `X-API-Key` header
maangta hai. Bhejne wala `Idempotency-Key` header de to wahi request
dobara aane par naya lead nahi banta, purana wapas milta hai.

Scoring: title 30 + company size 30 + industry 25 + hiring signal 15 = 100.

## Local chalao

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate   |   Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Bina kisi setting ke SQLite file (`leads.db`) banegi. Docs: http://127.0.0.1:8000/docs

```bash
curl -X POST http://127.0.0.1:8000/webhooks/lead \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: demo-1" \
  -d '{"name":"Priya Sharma","email":"priya@example.com","title":"VP Sales",
       "company":"Acme","company_size":120,"industry":"SaaS",
       "hiring_signal":true,"source":"clay"}'
# -> 201, score 100, route "sales". Wahi dobara bhejo -> 200, duplicate:true
```

Tests:

```bash
pytest -v   # 25 tests
```

Docker (API + PostgreSQL):

```bash
docker compose up --build
```

## Deploy: Render (free) + Neon (free PostgreSQL)

Paisa nahi lagega. Do free account chahiye: GitHub (code), Neon (database),
Render (server).

1. **GitHub:** is folder ko ek naye repo me push karo.
2. **Neon:** neon.tech par free project banao, connection string copy karo
   (`postgresql://...` wala). Free plan: 1 GB storage, expiry nahi,
   idle par database so jata hai (scale-to-zero) aur pehli request par
   khud jaag jata hai.
3. **Render:** render.com par **New → Blueprint** chuno, repo connect karo.
   Repo me `render.yaml` hai, Render khud padh lega: free plan, build/start
   command, `/health` check. Deploy ke time `DATABASE_URL` poochhega —
   wahan Neon wala connection string paste karo. `API_KEY` Render khud
   generate karega (dashboard → Environment me dikhegi).
4. Deploy ke baad `https://<tumhara-app>.onrender.com/health` kholo.
   `{"status":"healthy","database":"ok",...}` aaya matlab live hai.
5. Lead bhejte time `X-API-Key` header me wahi generated key lagao.

**Free plan ke catches, sach ye hai:**

- Render free service **15 minute idle rehne par so jati hai**. Agli
  request par jaagne me lagbhag **1 minute** lag sakta hai. Demo se pehle
  ek baar `/health` khol ke jaga lena.
- Neon free database bhi idle par sota hai, pehli query thodi slow hogi.
- Ye portfolio/demo ke liye sahi hai, asli production traffic ke liye nahi.

`DATABASE_URL` me `postgres://` ya `postgresql://` dono chalenge — code
SQLAlchemy ke liye khud normalize kar deta hai.

### Optional: AWS

AWS EC2 par bhi chal sakta hai (Dockerfile ready hai), par wahan paisa
lag sakta hai — free tier ki shartein aur billing alert pehle check karo.
Is project ke liye Render + Neon free route hi kaafi hai.

## Honest limits

- **Slack/HubSpot mock hai.** Default me koi external call nahi jaati,
  sirf log likhta hai. Asli Slack webhook URL `.env` me daalo aur
  `NOTIFICATIONS_ENABLED=true` karo to Slack message jayega; HubSpot
  sync abhi stub hai, asli API call code me nishan lagi jagah par lagegi.
- **Email verification format-only hai.** Galat format rukta hai aur
  email lowercase hoke dedupe hota hai, par mailbox sach me hai ya nahi
  ye check nahi hota. Uske liye alag verification service lagegi.
- **Scoring rule-based hai, LLM nahi hai.** Number fixed niyamo se banta
  hai, isliye har score ki wajah saaf dikhti hai.
- Rate limit in-memory hai — ek hi server instance ke liye sahi hai,
  kai instance chalao to Redis lagega.
