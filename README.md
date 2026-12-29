# AI INNOVATE — Real-World Problem Solving Ecosystem

A Flask + SQLite buildathon project where people can publish real-world problems, explore ideas, discuss improvements and get a structured solution plan.

## Features
- Responsive startup-style interface
- English / Hinglish language toggle (Roman Hindi, not Devanagari); choice is saved in the browser
- Register, login and logout
- Submit and explore problems with search and category filters
- Solution analysis: Gemini-powered when an API key is configured; otherwise clearly labelled starter guidance
- Feedback on individual problems and a community discussion board
- About, contact and health-check pages

## Run locally
1. Install Python 3.10 or newer.
2. Extract this ZIP and open the `AI_INNOVATE_FULL_PROJECT` folder in VS Code.
3. Open terminal in that folder:
   ```bash
   python -m venv .venv
   # Windows:
   .venv\\Scripts\\activate
   # macOS/Linux:
   source .venv/bin/activate
   pip install -r requirements.txt
   python app.py
   ```
4. Open http://127.0.0.1:5000

## Enable Gemini AI
1. Copy `.env.example` to `.env` and add your own Gemini API key.
2. Set environment variables in your terminal before running. Flask does not automatically load `.env` in this starter.
   - PowerShell: `$env:GEMINI_API_KEY="your-key"`
   - macOS/Linux: `export GEMINI_API_KEY="your-key"`
3. Restart the app. Without a key, the app uses starter guidance and labels it honestly.

## Before public deployment
This is a buildathon starter, not a production-hardened service. Before deploying publicly:
- Set a strong `SECRET_KEY` using environment variables.
- Add CSRF protection, rate limiting, email verification, moderation/reporting and stronger abuse controls.
- Review privacy and data-retention requirements; do not collect unnecessary personal data.
- Use HTTPS and a production WSGI server (for example, gunicorn).
- Configure a managed database and backups.
- Never commit API keys, `.env`, database files, or real user data to GitHub.

## Important
No real email/contact address is configured. Add only a dedicated contact address that you control and are comfortable publishing. The founder text is editable in `templates/about.html`.


## Enable real Gemini AI (one-time setup)
1. Open https://aistudio.google.com/ and create your own Gemini API key.
2. Copy `.env.example` to a file named `.env` in the project folder.
3. Paste your key after `GEMINI_API_KEY=` in `.env`.
4. Run `pip install -r requirements.txt`, then `python app.py`.
5. Submit a problem. A successful response is labelled **Gemini AI analysis**.

The ZIP already contains the integration code; only the private API key must come
from your own Google account. Never publish `.env` or your key on GitHub.
See `GEMINI_SETUP.txt` for beginner-friendly steps. If no key is configured or
the API is temporarily unavailable, the site clearly labels its fallback guidance.
