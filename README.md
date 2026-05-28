# VAPA Coach — vapacoach.au

Public information site and private coach resources area for the
**Victorian Amateur Pistol Association (VAPA)** coaching community.

- **Public site**: ISSF coaching info, VAPA coach pathway, public resources.
- **Members area** (`/members/`): Django-authenticated coaches see the full
  private file library.
- **Admin** (`/admin/`): jazzmin-themed Django admin for managing users,
  categories, and uploading/curating files (public vs members-only).

## Architecture

```
nginx ──► static frontend  (/opt/vapacoach/index.html + css/ js/ images/)
      └─► gunicorn (unix socket) ──► Django (vapa_site)
                                      ├── core           (placeholder)
                                      └── files          (CoachFile, Category)
```

SQLite for now (lightweight; can swap to MariaDB later).
Static assets served by nginx; uploaded media proxied to Django so
auth on `/media/coach-files/...` can be enforced via the
`/members/download/<pk>/` view.

## Local dev

```bash
cd server
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
VAPA_DEBUG=1 python manage.py migrate
VAPA_DEBUG=1 python manage.py createsuperuser
VAPA_DEBUG=1 python manage.py runserver
```

Frontend can be served standalone with:
```bash
python3 -m http.server 8000 --directory .
```

## Deployment

Production host: `ubuntu@130.162.194.39` (vapacoach.au)

Layout on the server:
- `/opt/vapacoach/`           code + venv + static frontend
- `/etc/vapa/secret_key`      Django SECRET_KEY (root:www-data 0640)
- `/etc/nginx/sites-enabled/vapacoach`
- `/etc/systemd/system/vapacoach.service` (copy of `server/deploy/gunicorn.service`)
- `/run/vapacoach/gunicorn.sock`
- TLS via certbot (Let's Encrypt) for `vapacoach.au` and `www.vapacoach.au`

Deploy is currently a manual rsync — see this repo's commit history.
