# SkillSetu

SkillSetu is a Django 5 academia–industry collaboration portal for skill mapping, internships and placements.

## Setup
```powershell
python -m pip install -r requirements.txt
$env:DJANGO_DEBUG = "True"
$env:DJANGO_SECRET_KEY = (python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())")
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Open `http://127.0.0.1:8000/`.

The generated development key applies only to the current PowerShell session.
Set a persistent, private `DJANGO_SECRET_KEY`, set `DJANGO_DEBUG=False`, and
configure `DJANGO_ALLOWED_HOSTS` for the deployed domain before production use.
The project refuses to start in production mode without `DJANGO_SECRET_KEY`.

The Placement Admin workspace is available at `/placement-admin/dashboard/`; Django's built-in administration remains at `/admin/`.

Challenge submissions include an optional **JavaScript-only** browser runner. It uses a sandboxed iframe and a short execution timeout; it is not a multi-language compiler and does not execute submitted code on the server.

## Demo credentials
These accounts are created by `seed_demo` for local development only. Do not
run the demo seed command in production; change or disable demo credentials
before any public deployment.

| Role | Username | Password |
|---|---|---|
| Placement Admin | `admin` | `demo123` |
| Student | `student1` | `demo123` |
| Faculty | `faculty1` | `demo123` |
| Recruiter | `recruiter1` | `demo123` |

The seed command is safe to rerun.
