# NEXUS

NEXUS is a hackathon collaboration platform with a Flask API, SQLite storage, and a glassmorphism-style web UI (HTML, CSS, and vanilla JavaScript).

## Cursor / VS Code extensions

Install and enable these extensions in Cursor for the best experience:

- Python (Microsoft)
- Pylance
- SQLite Viewer
- Prettier
- Error Lens
- GitLens

If any are missing, open the Extensions view (`Ctrl+Shift+X`), search by name, and install them.

## Python environment

From the `nexus-platform` directory:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Select the interpreter **`venv\Scripts\python.exe`** in Cursor (Command Palette → “Python: Select Interpreter”).

## Run locally

```powershell
cd nexus-platform
.\venv\Scripts\python.exe backend\app.py
```

Open **http://127.0.0.1:5000** in your browser.

## Default admin

- **Email:** admin04@gmail.com  
- **Password:** admin04@gmail.com  

Admins approve signups, manage projects (including “send for correction”), and assign reputation points. The admin panel is linked from **Settings** on the dashboard or profile (and from **Settings → Admin Mode**).

## Project layout

- `backend/` — Flask app, models, routes, utilities  
- `frontend/` — HTML pages served by Flask  
- `assets/` — Shared CSS and JavaScript  
- `database/` — SQLite file `nexus.db` (created on first run)  
- `uploads/` — User uploads (created on first run)  

## Notes

- New users register with **pending approval** until an admin approves them; pending accounts cannot sign in.  
- Set a production `SECRET_KEY` via the environment variable `NEXUS_SECRET_KEY` before deploying.
