# Project 2 — Poora Setup aur Deploy Guide

Project: **GTM Lead Scoring & Routing API**
Stack: Python + FastAPI + SQLAlchemy + PostgreSQL/SQLite
Deploy route: **GitHub → Neon PostgreSQL → Render**
Paisa: free route. AWS abhi nahi use karna hai.

---

## 0. Pehle samjho kya-kya lagega

1. **Python 3.12** — project chalane ke liye.
2. **VS Code** — code dekhne/edit karne ke liye.
3. **Git** — code GitHub par bhejne ke liye.
4. **GitHub account** — code online rakhne ke liye.
5. **Neon account** — free PostgreSQL database ke liye.
6. **Render account** — FastAPI server online chalane ke liye.

Docker optional hai. Deploy ke liye Docker zaroori nahi hai, kyunki Render
`render.yaml` se Python app seedha chalayega.

---

## 1. Project download aur unzip

1. `project-2-deploy-ready.zip` download karo.
2. Zip par right-click karke **Extract All** karo.
3. Extracted folder ka naam `project-2-deploy-ready` hoga.
4. Folder ko VS Code me kholo: **File → Open Folder**.
5. VS Code me terminal kholo: **Terminal → New Terminal** ya `Ctrl + ``.

Folder ke andar ye main cheezein dikhni chahiye:

```text
project-2-deploy-ready/
├── app/
│   ├── config.py
│   ├── database.py
│   ├── main.py
│   ├── models.py
│   ├── notifications.py
│   ├── schemas.py
│   └── scoring.py
├── tests/
├── render.yaml
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── README.md
└── SETUP-DEPLOY-GUIDE.md
```

---

## 2. Python aur Git check karo

VS Code terminal me ye commands chalao:

```powershell
python --version
git --version
```

Python 3.12 ke aas-paas dikhna chahiye. Agar `python` command kaam na kare
to ye try karo:

```powershell
py --version
```

Agar dono fail ho jayein to python.org se Python install karo aur install
karte time **Add Python to PATH** wala option tick karo. Phir VS Code band
karke dobara kholo.

Git na ho to git-scm.com se Git install karo.

---

## 3. Virtual environment banao

Virtual environment matlab project ke liye alag Python dabba, taaki is
project ki libraries doosre project se takrayein nahi.

Project folder ke andar terminal me chalao:

```powershell
python -m venv .venv
```

Phir use activate karo:

```powershell
.\.venv\Scripts\Activate.ps1
```

Activate hone ke baad terminal line ke shuru me `(.venv)` dikhega.

Agar PowerShell script chalane se roke aur execution policy error aaye, to
sirf current terminal ke liye ye chalao:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Mac/Linux par activate command alag hai:

```bash
source .venv/bin/activate
```

---

## 4. Libraries install karo

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Ye FastAPI, Uvicorn, SQLAlchemy, Pydantic, PostgreSQL driver aur pytest
install karega.

---

## 5. Local `.env` file banao

`.env.example` ki copy bana kar `.env` naam do:

```powershell
copy .env.example .env
```

Local practice ke liye `.env` me ye values rakho:

```env
DATABASE_URL=sqlite:///./leads.db
API_KEY=
ENVIRONMENT=development
RATE_LIMIT_PER_MINUTE=120
NOTIFICATIONS_ENABLED=false
SLACK_WEBHOOK_URL=
HUBSPOT_API_KEY=
```

Important baatein:

- Local me `API_KEY` khaali rakho, taaki bina key ke test kar sako.
- Asli `.env` file kabhi GitHub par mat bhejna.
- `.gitignore` me `.env` pehle se hai, phir bhi push se pehle check karna.
- Neon ka database password/connection string bhi GitHub par kabhi mat daalna.

Note: Code environment variables padhta hai. Agar `.env` file ka asar na
dikhe, to local SQLite default phir bhi chalega kyunki code me fallback hai.

---

## 6. Tests chalao

```powershell
pytest -v
```

Expected result: **25 tests pass**.

Agar test fail ho:

1. Error ki last 20-30 lines padho.
2. Check karo terminal me `(.venv)` dikh raha hai ya nahi.
3. `pip install -r requirements.txt` dobara chalao.
4. Error mujhe bhej do, khud guess karke code mat badlo.

---

## 7. Project local computer par chalao

```powershell
uvicorn app.main:app --reload --port 8000
```

Terminal me server chalne ki lines aayengi. Terminal band mat karo.

Browser me ye kholo:

```text
http://127.0.0.1:8000/health
http://127.0.0.1:8000/docs
```

`/health` par kuch aisa dikhna chahiye:

```json
{"status":"healthy","database":"ok","version":"1.0.0","environment":"development"}
```

`/docs` FastAPI ki automatic API documentation hai. Wahi se endpoints test
bhi kar sakte ho.

Server band karne ke liye usi terminal me `Ctrl + C` dabao.

---

## 8. Pehla lead bhej kar test karo

Ek doosra terminal kholo. Windows PowerShell me `curl.exe` use karo, sirf
`curl` nahi, kyunki PowerShell ka `curl` alag behave karta hai.

```powershell
curl.exe -X POST http://127.0.0.1:8000/webhooks/lead `
  -H "Content-Type: application/json" `
  -H "Idempotency-Key: demo-1" `
  -d "{\"name\":\"Priya Sharma\",\"email\":\"priya@example.com\",\"title\":\"VP Sales\",\"company\":\"Acme\",\"company_size\":120,\"industry\":\"SaaS\",\"hiring_signal\":true,\"source\":\"clay\"}"
```

Expected:

- HTTP status `201`
- `score: 100`
- `route: "sales"`
- `duplicate: false`
- `source: "clay"`

Wahi command dobara chalao. Dusri baar expected:

- HTTP status `200`
- `duplicate: true`
- Naya lead nahi banega.

Phir ye kholo:

```text
http://127.0.0.1:8000/leads
http://127.0.0.1:8000/stats
http://127.0.0.1:8000/leads/export.csv
```

`/stats` me `duplicates_blocked` ka real count dikhega.

---

## 9. Optional: Docker se local PostgreSQL chalao

Ye step deploy ke liye zaroori nahi hai. Sirf tab karo jab Docker Desktop
installed ho aur tum API + PostgreSQL dono local Docker me test karna chahte
ho.

```powershell
docker compose up --build
```

Phir browser me:

```text
http://127.0.0.1:8000/health
```

Band karne ke liye:

```powershell
docker compose down
```

Database volume bhi delete karna ho to:

```powershell
docker compose down -v
```

Sach ye hai ki hamari verification machine par Docker run nahi hua tha.
Isliye Docker wala raasta file-syntax level par ready hai, par pehla asli
PostgreSQL test Neon deploy par hoga.

---

## 10. GitHub repo banao

1. GitHub par login karo.
2. Upar right side **+ → New repository** chuno.
3. Repository name rakho, example:

```text
gtm-lead-scoring-api
```

4. Visibility **Public** rakho, taaki resume se recruiter code dekh sake.
5. **Add a README**, `.gitignore`, license wale options tick mat karo.
   Project me ye files pehle se hain.
6. **Create repository** dabao.
7. GitHub jo repo URL de, use copy karo. Example:

```text
https://github.com/Jay-122/gtm-lead-scoring-api.git
```

---

## 11. Code GitHub par push karo

Project folder ke terminal me chalao:

```powershell
git init
git add .
git status
```

`git status` me dhyaan se dekho ki `.env` aur `leads.db` list me na hon.
Agar dikhein to push mat karo, pehle mujhe batao.

Phir:

```powershell
git commit -m "Initial commit: GTM lead scoring API"
git branch -M main
git remote add origin https://github.com/Jay-122/gtm-lead-scoring-api.git
git push -u origin main
```

Upar wala URL example hai. Apne asli repo ka URL lagana.

Agar GitHub login maange to browser se login/authorize kar do. Password
terminal me mat likho.

Push ke baad GitHub repo refresh karo. `app`, `tests`, `render.yaml`,
`requirements.txt` aur `README.md` dikhne chahiye. `.env` nahi dikhni
chahiye.

GitHub Actions bhi chalega. Repo me **Actions** tab khol kar dekho tests
pass hue ya nahi.

---

## 12. Neon par free PostgreSQL database banao

1. `neon.tech` kholo.
2. **Sign up / Log in** karo. GitHub se login sabse aasan hai.
3. **New Project** ya **Create Project** chuno.
4. Project name rakho:

```text
gtm-lead-scoring-api
```

5. Region jo default/nearest mile, wahi rakho.
6. Project create karo.
7. Dashboard me **Connection string** ya **Connect** wala hissa kholo.
8. PostgreSQL connection string copy karo. Wo kuch aisi dikhegi:

```text
postgresql://username:password@host/database?sslmode=require
```

9. Is string ko kahin public jagah mat daalo. Ye database ka password hai.
10. String ko sirf Render ke `DATABASE_URL` me paste karna hai.

Neon free plan ki main baatein:

- 1 GB storage.
- Database 30 din me expire nahi hota.
- Idle rehne par database so jata hai aur pehli request par jaag jata hai.

---

## 13. Render par deploy karo

1. `render.com` kholo.
2. GitHub se login karo.
3. Render ko apne GitHub repo ka access do.
4. Dashboard me **New → Blueprint** chuno.
5. Apna `gtm-lead-scoring-api` repo select karo.
6. Render repo ki `render.yaml` file khud padhega.
7. Service name `lead-scoring-api` dikhega.
8. Plan **Free** hona chahiye. Paid plan select mat karo.
9. Deploy ke time Render `DATABASE_URL` maangega.
10. Wahan Neon wali poori connection string paste karo.
11. **Apply / Create / Deploy** dabao.
12. Build aur deploy complete hone ka wait karo.

`render.yaml` pehle se ye set karta hai:

```yaml
buildCommand: pip install -r requirements.txt
startCommand: uvicorn app.main:app --host 0.0.0.0 --port $PORT
healthCheckPath: /health
plan: free
ENVIRONMENT=production
RATE_LIMIT_PER_MINUTE=120
NOTIFICATIONS_ENABLED=false
```

`API_KEY` Render khud generate karega.

Agar Blueprint option na mile, to manual raasta:

1. **New → Web Service**.
2. GitHub repo connect karo.
3. Runtime: **Python**.
4. Build command: `pip install -r requirements.txt`
5. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
6. Plan: **Free**.
7. Environment variables me `DATABASE_URL`, `API_KEY`,
   `ENVIRONMENT=production`, `RATE_LIMIT_PER_MINUTE=120`,
   `NOTIFICATIONS_ENABLED=false` daalo.
8. Deploy karo.

---

## 14. Render se API key nikalo

Deploy ke baad Render dashboard me apni service kholo:

1. **Environment** tab par jao.
2. `API_KEY` ki value dekho/copy karo.
3. Ye key secret hai. GitHub, README, resume ya public post me mat daalo.
4. Lead bhejte time ye header lagega:

```text
X-API-Key: tumhari-render-wali-key
```

`/health` public hai, isliye uske liye key nahi chahiye. Baaki endpoints ke
liye production me key chahiye.

---

## 15. Live deploy verify karo

Render tumhe ek URL dega, example:

```text
https://lead-scoring-api.onrender.com
```

Pehle browser me kholo:

```text
https://lead-scoring-api.onrender.com/health
```

Expected:

```json
{"status":"healthy","database":"ok","version":"1.0.0","environment":"production"}
```

Pehli baar khulne me lagbhag ek minute lag sakta hai, kyunki Render free
service soyi hui hoti hai. Page refresh karke dobara dekho.

Phir docs kholo:

```text
https://lead-scoring-api.onrender.com/docs
```

Ab PowerShell se live lead bhejo. Neeche URL aur API key apni wali lagao:

```powershell
curl.exe -X POST https://lead-scoring-api.onrender.com/webhooks/lead `
  -H "Content-Type: application/json" `
  -H "X-API-Key: TUMHARI_API_KEY" `
  -H "Idempotency-Key: live-demo-1" `
  -d "{\"name\":\"Priya Sharma\",\"email\":\"priya-live@example.com\",\"title\":\"VP Sales\",\"company\":\"Acme\",\"company_size\":120,\"industry\":\"SaaS\",\"hiring_signal\":true,\"source\":\"clay\"}"
```

Expected: `201`, score `100`, route `sales`.

Wahi command dobara chalao. Expected: `200`, `duplicate: true`.

Phir stats check karo:

```powershell
curl.exe https://lead-scoring-api.onrender.com/stats `
  -H "X-API-Key: TUMHARI_API_KEY"
```

Agar `/health` healthy hai, lead 201 aaya, duplicate 200 aaya aur stats
chal raha hai, to deploy sach me live hai.

---

## 16. Deploy ke baad code update kaise karna hai

Jab bhi code badlo:

```powershell
pytest -v
git add .
git commit -m "Describe the change"
git push
```

Render GitHub repo se juda hai, isliye naya push aate hi naya deploy shuru
ho jayega. Render dashboard me **Events** ya **Logs** me deploy status
dekho.

Database ki table structure badalne wala change ho to seedha push mat karo.
Pehle migration ka sochna padega, kyunki abhi project `create_all` use
karta hai, Alembic migration nahi hai.

---

## 17. Common errors aur unka matlab

### `python` command nahi mil raha

Python install nahi hai ya PATH me nahi hai. `py --version` try karo.
Phir bhi na chale to Python dobara install karke **Add Python to PATH**
tick karo.

### PowerShell activate nahi kar raha

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### Port 8000 already use me hai

Doosra port use karo:

```powershell
uvicorn app.main:app --reload --port 8001
```

Phir URL me bhi `8001` lagao.

### Render par `DATABASE_URL` error

Check karo:

- Neon ki poori connection string paste hui hai ya nahi.
- String ke shuru/end me extra space to nahi hai.
- Neon project delete/pause to nahi ho gaya.
- Render Environment me variable ka naam exactly `DATABASE_URL` hai.

### Live endpoint par 401 aa raha hai

API key galat hai ya header missing hai. Header exactly aisa hona chahiye:

```text
X-API-Key: tumhari-key
```

### Pehli request bahut slow hai

Render free service so gayi thi. `/health` khol kar pehle jaga lo. Demo ya
interview se pehle ye zaroor karna.

### Lead par 422 aa raha hai

Data galat format me gaya hai. Email, company_size aur required fields check
karo. `/docs` se example dekh kar wahi shape bhejo.

---

## 18. Resume me kab aur kya likhna hai

Deploy live hone se pehle resume me **deployed/live** mat likho.

Live hone ke baad ye likh sakte ho:

- FastAPI lead-scoring API banayi jo webhook lead ko validate, dedupe,
  score aur sales/nurture route karti hai.
- Idempotency-Key aur email dedupe se duplicate lead roka.
- PostgreSQL, Docker, pytest aur GitHub Actions use kiye.
- Render par live deploy kiya, Neon PostgreSQL ke saath.

Ye mat likho jab tak sach me na ho:

- Slack/HubSpot live integration — abhi mock/stub hai.
- Email mailbox verification — abhi format check hi hai.
- LLM scoring — scoring rule-based hai.
- Latency/throughput number — load test ke baad hi likhna.
- Production users/revenue — abhi aisa proof nahi hai.

Interview se pehle ye flow apne shabdon me samajhna zaroori hai:

```text
Lead aaya
→ middleware ne request check ki
→ schema ne data validate kiya
→ idempotency aur email dedupe check hua
→ scoring ne 0-100 score diya
→ sales ya nurture route mila
→ database me save hua
→ background me notification hook chala
```

---

## 19. Final checklist

- [ ] Zip extract ho gaya
- [ ] Python version check ho gaya
- [ ] `.venv` ban gaya aur activate ho gaya
- [ ] `pip install -r requirements.txt` ho gaya
- [ ] `pytest -v` me 25 tests pass hue
- [ ] Local `/health` healthy aaya
- [ ] Local lead 201 aur duplicate 200 aaya
- [ ] GitHub repo ban gaya
- [ ] Code push ho gaya, `.env` push nahi hui
- [ ] Neon free database ban gaya
- [ ] Render Blueprint deploy ho gaya
- [ ] Live `/health` healthy aaya
- [ ] Live lead 201 aur duplicate 200 aaya
- [ ] Live `/stats` chal gaya
- [ ] Live link aur GitHub link resume ke liye save kar liye
- [ ] API key aur database string kahin public nahi daali

Jab live link ban jaye, mujhe bhej dena. Main bahar se `/health` aur API
check karke resume bullet aur demo flow taiyaar kar dunga.
