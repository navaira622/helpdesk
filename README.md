# IT Help Desk and Ticket Management System

project: IT Help Desk and Ticket Management System.

A web-based help desk where users report IT problems (network, hardware, software, account), technicians
work on them, and administrators watch performance. Built with **Python Flask**, **SQLite**, **Bootstrap 5**
and **Chart.js**. Everything (Bootstrap, icons, charts) is bundled in `static/`, so it works on a LAN
without internet. The app is served over **HTTPS**.

## Quick start (Windows PowerShell)

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open <https://127.0.0.1:5000>. Other computers on the same network use `https://<your-PC-IP>:5000`
(find the IP with `ipconfig`; allow Python through the Windows firewall if asked).

The certificate in `certs/` is self-signed, so the browser shows a warning the first time. Click
**Advanced**, then **Proceed** to continue.

Optional:

```powershell
python seed_demo.py              # demo users + 12 tickets
python -m unittest tests -v      # run the automated test cases
```

An existing `instance\helpdesk.db` from an older version is upgraded automatically on start-up.

## Screenshots

With the app running (and `python seed_demo.py` done once):

```powershell
pip install playwright
playwright install chromium
python capture_screenshots.py
```

## Logins

| Role | Email | Password |
|---|---|---|
| Admin (created automatically) | admin@helpdesk.com | admin123 |
| Technician (after `seed_demo.py`) | ali@helpdesk.com / sara@helpdesk.com | tech123 |
| Requester (after `seed_demo.py`) | maryam@example.com / bilal@example.com / hamza@example.com | user123 |

These are demo passwords. Change the admin password under **My profile** before any real use.

## Features

**Requesters** submit tickets (category, priority, optional screenshot/log), track status, add comments,
cancel a ticket, confirm a fix or reopen it, and rate the service 1-5 stars.

**Technicians** see their own tickets plus the unassigned queue, claim tickets, move them through the status
flow, log troubleshooting steps, attach files and write resolution details.

**Administrators** assign / reassign tickets (or auto-assign to the least busy technician), change priority,
manage users (create, change role, reset password, deactivate), edit system settings and see reports.

Also included: show/hide password button on every password box, ticket history timeline, search and filters
(text, status, priority, category, technician, overdue) with sorting and pagination, SLA targets and overdue
tracking, in-app notifications, reports with charts and CSV export, profile page with password change,
light/dark theme and a responsive layout.

### Ticket life cycle

```
Open -> Assigned -> In Progress -> Resolved -> Closed
  \         \            \             \-> In Progress (reopen)
   +---------+------------+--> Cancelled -> Open (admin reopens)
```

- Resolving needs resolution details; cancelling and reopening need a reason.
- The assigned technician (or an admin) resolves; the requester or admin closes.

### Default SLA targets (editable under Settings)

Critical 4 h, High 8 h, Medium 24 h, Low 72 h.

## Motion and sound effects

The interface has a few small animations and optional sound effects (`static/css/fx.css`, `static/js/fx.js`).

- **Motion:** the dashboard and login screen animate in, stat numbers count up, the bell rings once when there are unread notifications, overdue tickets pulse gently, buttons show a spinner after a form is sent, and switching theme crossfades. Turned off automatically when the system "reduce motion" setting is on.
- **Sound:** four soft, single-note sounds made in the browser (no audio files): a bell for a new notification, a short confirmation tone when something is saved or created, a low tone for an error, and a quiet tap when a star rating is picked. There is no sound on ordinary button clicks. They are **off by default**. Click the speaker icon in the top bar (or "Sound effects" on the login page) to switch them on; the choice is remembered in the browser.

## Project structure

```
app.py              Flask app: models, routes, access control, reports
seed_demo.py        demo data
tests.py            19 automated test cases
capture_screenshots.py   takes the report screenshots automatically (Playwright)
requirements.txt
certs/              TLS certificate and key used for HTTPS
templates/          Jinja pages (base, dashboard, tickets, reports, admin ...)
static/             css/app.css, css/fx.css, js/app.js, js/fx.js, vendor/ (Bootstrap, icons, Chart.js - offline)
docs/schema.sql     database schema
docs/Project_Report.docx, docs/Project_Presentation.pptx   report and slides
docs/TEST_CASES.md  test case table; docs/diagrams/  ER, architecture and life-cycle images
Dockerfile, docker-compose.yml   optional deployment
```

Data lives in `instance/` (`helpdesk.db`, `uploads/`, `secret_key`). Back that folder up.

## Database tables

`user`, `ticket`, `ticket_history`, `attachment`, `notification`, `setting` (see `docs/schema.sql`).

## Configuration (environment variables, all optional)

| Variable | Meaning |
|---|---|
| `HELPDESK_SECRET` | Flask secret key. If unset, a random key is created once in `instance/secret_key`. |
| `HELPDESK_DB` | Database URL, default `sqlite:///helpdesk.db` (inside `instance/`). |
| `HELPDESK_UPLOADS` | Folder for attachments. |
| `HELPDESK_DEBUG=1` | Debug mode with auto-reload. Only on your own PC: it lets anyone on the network run code. |
| `PORT`, `HELPDESK_HOST` | Port (5000) and bind address (0.0.0.0). |

PowerShell example: `$env:HELPDESK_DEBUG="1"; python app.py`

## Docker (optional)

```
docker compose up --build
```

## Security notes

Passwords are hashed, forms have CSRF protection, uploads are restricted by type and size and are only served
to people allowed to see the ticket, login is rate limited (5 failures locks that email+IP for 5 minutes),
and role checks run on the server for every action. The server uses **HTTPS** with a TLS certificate stored
in `certs/`, so passwords and cookies are encrypted while travelling over the network (in Wireshark the
traffic appears as encrypted TLS, not readable text). The certificate is self-signed for the lab, so browsers
show a warning. A real deployment would use a certificate from a trusted authority (for example Let's Encrypt
behind nginx).

## Test cases

Run `python -m unittest tests -v`. They cover ticket creation, assignment, status update, resolution, closure,
rating, access control, search/filters, claiming and auto-assignment, cancel/reopen, attachments, login lockout,
account deactivation, password change, SLA settings and a smoke test of every page for every role.

## Git

```
git init
git add .
git commit -m "IT Help Desk: complete application"
```
