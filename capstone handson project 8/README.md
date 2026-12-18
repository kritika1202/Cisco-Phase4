# NetPulse - Capstone Hands-on Project 8

An independent Django/SQLite implementation. It does not use the FastAPI
application, React frontend, or database from earlier projects.

## Setup

Requires Python 3.11 or newer. From this folder:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export DJANGO_SECRET_KEY="$(python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())')"
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_devices
python manage.py runserver 127.0.0.1:8085
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1` and set
`$env:DJANGO_SECRET_KEY = python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`.
Store your own key securely and reuse it between restarts; it is not included
in the repository. Create the admin account interactively and do not share
its password. These settings are for local learning, not production.

Open `/` for the dashboard, `/devices/` for the searchable inventory and
`/admin/` for Django Admin. The Add device links use Django Admin and require
an authenticated staff user with permission to add devices.

## Data and validation

`python manage.py seed_devices` adds 15 demo devices with 11 online, 4 offline,
and five locations on an empty database. Repeating it skips existing IDs and
never updates learner records. Counts shown by the dashboard are always actual
database counts, so existing records may change those totals.

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py showmigrations devices
python manage.py test
```

The default database is this folder's `db.sqlite3` and is ignored by Git.
For isolated experiments, set `NETPULSE_DB_PATH` to a separate SQLite path.
Tests use Django's isolated test database.

Django's request flow is browser -> URL -> view -> model/ORM -> SQLite ->
template -> browser. Try `python manage.py shell` and query:

```python
from devices.models import Device
Device.objects.all()
Device.objects.count()
Device.objects.filter(status="Offline")
Device.objects.filter(device_type="Router")
Device.objects.filter(location="Chennai")
Device.objects.filter(device_name__icontains="router")
```

The ORM translates these expressions into SQL SELECT, COUNT, WHERE and
case-insensitive matching. Screenshots and command output are in
`evidence/hands-on-8/`. Admin add/search/filter are tested with an isolated
test user; to capture your own authenticated Admin CRUD screenshot, create
your superuser interactively and sign in locally.
