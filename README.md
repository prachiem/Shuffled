# Shuffled

Type a word, get a deck of quiz questions to play. Frontend + Flask
backend, with a real AI (Claude) generating trivia for any topic, and
a built-in offline fallback so the app never fully breaks.

```
shuffled/
├── app.py              Flask backend + /api/generate-quiz
├── templates/
│   └── index.html       The entire frontend (HTML/CSS/JS, one file)
├── requirements.txt
├── .env.example         Copy to .env and add your API key
├── Procfile              For gunicorn-based deploys (Render/Railway/Heroku)
└── README.md
```

## How it works

- **Frontend** (`templates/index.html`): the whole UI — landing
  screen, particle background, card-based quiz, results screen.
  Pure HTML/CSS/JS, no build step, no frameworks.
- **Backend** (`app.py`): a small Flask app with one real endpoint,
  `/api/generate-quiz?topic=...`, which calls the Anthropic API and
  asks Claude to write 8 trivia questions about the topic, returned
  as JSON.
- **Fallback**: if the backend isn't running, has no API key, or the
  request fails for any reason, the frontend automatically falls
  back to its own local question generator (a curated bank for a
  few topics, plus an algorithmic word-play generator that works for
  literally any input). You'll never see a broken screen — worst
  case, you get local questions instead of AI ones.

## Run it locally

**1. Install dependencies** (Python 3.9+ recommended):

```bash
cd shuffled
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

**2. Add your API key**

```bash
cp .env.example .env
```

Open `.env` and paste in a real key from
[console.anthropic.com](https://console.anthropic.com/settings/keys).

> Skip this step if you just want to try the app — it'll still run
> and use the local fallback generator instead of live AI questions.

**3. Run the server**

```bash
python app.py
```

Open **http://localhost:5000** — that's it. The frontend is served
by Flask directly, so there's no separate frontend server or CORS
setup needed.

## Deploying

This is a standard Flask app, so it works on any host that runs
Python. Two easy free-tier options:

### Render.com
1. Push this folder to a GitHub repo.
2. On Render: New → Web Service → connect the repo.
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn app:app`
5. Add an environment variable: `ANTHROPIC_API_KEY` = your key.
6. Deploy — Render gives you a live URL.

### Railway.app
1. Push this folder to a GitHub repo.
2. New Project → Deploy from GitHub repo.
3. Railway auto-detects the `Procfile` and installs `requirements.txt`.
4. Add `ANTHROPIC_API_KEY` under Variables.
5. Deploy.

Both platforms auto-provide the `PORT` environment variable, which
`app.py` already reads.

## Notes / things you can tweak

- **Model**: `app.py` uses `claude-sonnet-5`. Swap the `MODEL`
  constant to `claude-haiku-4-5-20251001` for faster/cheaper
  generation if you're deploying somewhere with real traffic.
- **Question count/mix**: edit the rules inside `SYSTEM_PROMPT` in
  `app.py`.
- **Curated local topics**: edit the `BANKS` object near the top of
  the `<script>` tag in `templates/index.html`.
- **Colors/theme per topic**: edit the `THEMES` object in the same
  script block — anything not matched there gets a deterministic
  hash-based color instead, so every topic still looks distinct.
