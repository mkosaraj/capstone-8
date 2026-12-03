# NetPulse (Django) – Hands-On 8

An independent Django implementation of the NetPulse network-monitoring scenario. It uses its own SQLite database (`db.sqlite3`) and does not connect to the earlier FastAPI/React app.

## Project vs app

- **Project** (`netpulse_django/`): site-wide configuration – settings, root URLs, WSGI/ASGI.
- **App** (`devices/`): a reusable feature module – models, admin, tests for network devices.

## Setup

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If PowerShell blocks the activation script, run once:
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

(Linux/macOS: `source .venv/bin/activate`.)

## Migrations

```powershell
python manage.py check
python manage.py makemigrations
python manage.py migrate
python manage.py makemigrations --check --dry-run   # confirms no pending model changes
python manage.py showmigrations devices
```

`makemigrations` turns model changes into migration files; `migrate` applies them to `db.sqlite3`.

## Admin

Create an admin account interactively (you will be prompted for username, email and password – never commit credentials):

```powershell
python manage.py createsuperuser
python manage.py runserver 8000
```

Open http://127.0.0.1:8000/admin/ and use **Devices** to create, view, edit and delete records. The list supports search by device ID/name/IP, filters by type/status, and is ordered by device ID. If ports 8000/8001 are busy, use `python manage.py runserver 8085`.

## Frontend routes

| URL | Purpose |
|---|---|
| `/` | Overview dashboard: total, online, offline, distinct locations |
| `/devices/` | Inventory with search (`q`) and filters (`device_type`, `status`) |
| `/admin/` | Django Admin (Add Device buttons link to `/admin/devices/device/add/`) |

## Seed data

```powershell
python manage.py seed_devices
```

Inserts 15 predefined devices (5 Router, 5 Switch, 5 Server; 11 Online, 4 Offline) across Chennai, Bengaluru, Hyderabad, Coimbatore and Mumbai, with private IPs and IDs `NP-RTR-001`..`NP-SRV-005`.

- Uses `get_or_create(device_id=..., defaults=...)`, so it is safe to re-run.
- Never updates, resets or deletes existing records, including learner records that reuse a seed ID.
- Prints `Created`, `Already existing` and `Current total devices`.

Expected dashboard on a fresh database: **15 total, 11 online, 4 offline, 5 locations**. Any records you added manually are included, so your totals will be higher.

## Django ORM examples

```powershell
python manage.py shell
```

```python
from devices.models import Device
Device.objects.all()
Device.objects.count()
Device.objects.filter(status="Online")
Device.objects.filter(device_type="Router")
Device.objects.filter(location="Chennai")
Device.objects.filter(device_name__icontains="switch")
print(Device.objects.filter(status="Online").query)  # view the generated SQL
```

| ORM | Approximate SQL |
|---|---|
| `Device.objects.all()` | `SELECT * FROM devices_device ORDER BY device_id` |
| `.count()` | `SELECT COUNT(*) FROM devices_device` |
| `.filter(status="Online")` | `... WHERE status = 'Online'` |
| `.filter(device_name__icontains="switch")` | `... WHERE device_name LIKE '%switch%' ESCAPE '\'` |
| `.values("location").distinct().count()` | `SELECT COUNT(*) FROM (SELECT DISTINCT location ...)` |

QuerySets are lazy: SQL runs only when results are needed (iteration, `count()`, `list()`, template rendering). Values are passed as parameters, which prevents SQL injection.

## MTV request flow

Browser → URLconf (`netpulse_django/urls.py` → `devices/urls.py`) → View (`devices/views.py`) → Model/ORM (`Device.objects...`) → SQLite (`db.sqlite3`) → Template (`devices/templates/devices/*.html`) → HTML response to browser.

## Screenshot checklist

- [ ] `python manage.py seed_devices` output (first run and re-run showing `Created: 0`)
- [ ] Dashboard `/` showing 15 / 11 / 4 / 5 (or your actual totals)
- [ ] Inventory `/devices/` with all devices
- [ ] Inventory search (e.g. `q=Mumbai`) and type/status filters applied
- [ ] Filtered empty state (e.g. `q=nomatch`)
- [ ] Add Device button opening the Django Admin add form
- [ ] Admin device list with search and type/status filters
- [ ] `python manage.py test` output showing all tests passing

## Tests

```powershell
python manage.py test
```

Tests use a separate temporary database, so they never touch `db.sqlite3`.
