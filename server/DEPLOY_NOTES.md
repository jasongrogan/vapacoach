# VAPA Coach Phase 1 - production deploy steps (NOT yet deployed)

Run on the server (venv at the usual REMOTE path; use `VAPA_SECRET_FILE=/etc/vapa/secret_key`).

1. Back up `server/db.sqlite3`.
2. Copy/pull the code (new app `server/coaching/`, `server/templates/coaching/`, edits to `vapa_site/settings.py`, `vapa_site/urls.py`, `requirements.txt`).
3. `pip install -r requirements.txt` (adds `djangorestframework`).
4. `python manage.py makemigrations --check` (should report no changes), then `python manage.py migrate` (applies `authtoken` and `coaching.0001_initial`).
5. `python manage.py collectstatic --noinput`.
6. Create the group: Django admin > Groups > add "Head of Coaching", then add the head coach user to it (or just set `is_staff`). Optionally add a CoachProfile per coach (club, TPA id) in admin.
7. Restart gunicorn (e.g. `sudo systemctl restart <gunicorn service>`).
8. Smoke test: `curl -X POST https://vapacoach.au/api/auth/token/ -H 'Content-Type: application/json' -d '{"username":"...","password":"..."}'`, and open `/members/dashboard/` as the head coach (non-head coaches get 403).

nginx: no change needed. `/api/` and `/members/` are already proxied to gunicorn. Do not add CORS.

Notes:
- Throttle counters use Django's default per-process cache (LocMemCache). With several gunicorn workers the limits apply per worker; switch to a shared cache (file/redis) if strict limits matter.
- Local dev needs Python 3.12/3.13; Python 3.15 pre-release breaks Django 5.1 template rendering.
