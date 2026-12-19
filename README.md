# Anubhav (अनुभव)

**Every machine remembers how it was fixed.**

In many factories, the fix for a repeat machine fault is known by one experienced operator and is
rarely written down. Anubhav lets that operator explain it by voice. It asks for what is missing,
writes a step-by-step card, has a supervisor verify it, and reads the steps aloud to the next
technician.

**Demo video:** https://youtu.be/vOyFtHZL0hw

Built for the WeMakeDevs x AWS Winter Hacks hackathon.

## How it works

1. **Scan:** the operator scans the QR sticker on a machine.
2. **Speak:** they explain the fix in Hindi, English or a mix.
3. **Follow-ups:** the app asks only about what is still missing: cause, safety, tools, how to check.
4. **Card:** it writes the steps, each with the operator's own words.
5. **Verify:** a supervisor, never the author, approves the card.
6. **Reuse:** a junior searches, ticks the safety items, and follows the steps read aloud.
7. **Risk:** managers see which machines only one person knows.

## Features

- Voice interview with typed answers as a fallback
- Cards for three kinds of work: fix, setup and tuning
- Guided mode: safety gate first, then one step at a time, with the expert's original voice
- Photos on cards and steps, editing before verification, Worked / Did not work feedback
- Search by meaning, per machine or across all machines, typed or spoken
- QR stickers, knowledge-risk screen, offline reading, installable web app, English and Hindi

## Architecture

```mermaid
flowchart LR
  phone["Mobile web app<br/>React"]
  subgraph aws["AWS"]
    fn["Lambda + Function URL<br/>website and FastAPI"]
    s3[("S3<br/>audio and photos")]
    db[("RDS PostgreSQL<br/>machines, people, cards")]
    polly["Polly<br/>text to speech"]
  end
  ai["AI service<br/>speech to text, language model"]

  phone -->|HTTPS| fn
  phone -.->|upload with signed URL| s3
  fn --> s3
  fn --> db
  fn --> polly
  fn --> ai
```

### Why these AWS services

| Service | Job | Why |
|---|---|---|
| Lambda | Serves the website and the API | Runs only on requests; no server to manage |
| Lambda Function URL | Public HTTPS address | Writing a card takes two AI calls and can outlast a 29 second gateway limit |
| S3 | Voice recordings and photos | Phones upload directly; the bucket stays private and encrypted |
| RDS for PostgreSQL | Machines, people, cards, feedback | The data is related: who said it, who checked it, which machine |
| Polly | Reads the steps aloud | Keeps the technician's hands on the machine |
| SAM / CloudFormation | Defines the stack | The whole setup is code (`template.yaml`) |

## Technical implementation

**The interview ends because code decides it.** Each card type has a fixed checklist
(`backend/app/checklists.py`). The model only judges what an answer already covers and words the next
question. A question that fails validation is replaced by a written fallback.

**The draft is checked against the recording.** Every step carries a quote from the transcript. A
second model pass removes steps and details the transcript does not support, and part numbers that
were never spoken are cleared (`backend/app/services/pipeline.py`).

**Verification is enforced on the server.** An author cannot approve their own card. The rules live
in `backend/app/domain.py`.

**Uploads skip the function.** The API returns a short-lived signed URL and the phone uploads
straight to S3. Locally the same interface writes to a folder.

**Providers are swappable.** The language model, speech to text, text to speech and storage sit
behind small interfaces in `backend/app/services/`, chosen by environment variables.

**One function serves everything.** `backend/app/web.py` sends `/api/...` to FastAPI and serves the
built web app for every other path.

### Stack

| Layer | Used |
|---|---|
| Frontend | React 19, TypeScript, Vite, React Router, TanStack Query, service worker |
| Backend | Python, FastAPI, Pydantic, psycopg 3, Mangum |
| Database | PostgreSQL 16 |
| AI | Groq for speech to text and language models |
| Infrastructure | AWS SAM, GitHub Actions |

## Run it on your computer

You need Docker, Python 3.11 or newer, Node 22 and a [Groq API key](https://console.groq.com).
No AWS account is needed for local use.

```bash
cp .env.example .env              # then put your GROQ_API_KEY in .env
docker compose up -d db

cd backend
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
python -m scripts.migrate --seed  # tables and example data
uvicorn app.main:app --reload     # API on http://localhost:8000

# in a second terminal
cd frontend
npm install
npm run dev                       # app on http://localhost:5173
```

Open http://localhost:5173 and choose a role:

| Role | Try this |
|---|---|
| Experienced operator | Pick a machine and record a fix |
| Supervisor | Open Review and verify the card |
| Junior technician | Search for the fault and follow the guided steps |
| Plant manager | See which machines are at risk |

Read-aloud needs a voice service: set `TTS_PROVIDER=polly` with AWS credentials configured, or
`TTS_PROVIDER=sarvam` with a `SARVAM_API_KEY`.

## Deploy to AWS

You need the AWS CLI, the SAM CLI and a PostgreSQL database reachable from Lambda, such as RDS.

```bash
# create the tables once
DATABASE_URL="postgresql://USER:PASSWORD@HOST:5432/anubhav?sslmode=require" \
  python -m scripts.migrate --seed            # run inside backend/

bash deploy/build_lambda.sh                   # builds the web app and the Lambda package
sam deploy --guided                           # asks for DatabaseUrl, GroqApiKey, TtsProvider=polly
```

The `SiteUrl` output is the address of the app. CloudFront is optional (`UseCloudFront=true`); it
then needs `deploy/deploy_site.sh` to upload the website.

## Tests

```bash
cd backend  && pytest && ruff check .
cd frontend && npm run typecheck && npm test && npm run build
```

Backend tests use a real PostgreSQL database and need no AWS account.

## Project layout

```
backend/app/           API routes, interview flow, rules, AI prompts, database schema
backend/scripts/       migrate, provider checks, sample voice tools
backend/tests/         API, rules, providers, Lambda entry
frontend/src/          pages, components, API client, translations
deploy/                Lambda build and website upload
template.yaml          AWS infrastructure
```

## Limits of this version

- Sign-in is a role picker for the demo, not real authentication.
- Machines, people and cards are example data.
- Free AI services should not be used with real workers' recordings.
- Before real use, the database belongs in a private network and accounts in Amazon Cognito.

## Credits

- Groq (speech to text and language models), Amazon Polly (read-aloud), Sarvam (voices).
- Google Gemini made the factory images in the demo video.
- Open source: FastAPI, React, Vite, PostgreSQL and the libraries listed in `pyproject.toml` and
  `package.json`.
