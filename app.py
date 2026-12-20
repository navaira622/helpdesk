import csv
import io
import os
import secrets
import time
from datetime import datetime, timedelta, timezone
from functools import wraps

from flask import (Flask, render_template, request, redirect, url_for, flash,
                   abort, session, Response, g, send_from_directory)
from flask_sqlalchemy import SQLAlchemy
from flask_login import (LoginManager, UserMixin, login_user, logout_user,
                         login_required, current_user)
from sqlalchemy import or_, case, func, inspect, text
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)


def load_secret_key():
    """Use HELPDESK_SECRET if set, otherwise create a random key once and keep it in instance/."""
    env = os.environ.get("HELPDESK_SECRET")
    if env:
        return env
    os.makedirs(app.instance_path, exist_ok=True)
    path = os.path.join(app.instance_path, "secret_key")
    if os.path.exists(path):
        with open(path) as f:
            return f.read().strip()
    key = secrets.token_hex(32)
    with open(path, "w") as f:
        f.write(key)
    return key


app.config["SECRET_KEY"] = load_secret_key()
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("HELPDESK_DB", "sqlite:///helpdesk.db")
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024          # 5 MB uploads
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.path.exists(
    os.path.join(os.path.dirname(__file__), "certs", "cert.pem"))
app.config["UPLOAD_FOLDER"] = os.environ.get("HELPDESK_UPLOADS",
                                             os.path.join(app.instance_path, "uploads"))

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message = "Please log in to continue."
login_manager.login_message_category = "info"

# ---------- CONSTANTS ----------
ROLES = ["requester", "technician", "admin"]
CATEGORIES = ["network", "hardware", "software", "account"]
PRIORITIES = ["low", "medium", "high", "critical"]
STATUSES = ["open", "assigned", "in_progress", "resolved", "closed", "cancelled"]
ACTIVE_STATUSES = ["open", "assigned", "in_progress"]
PER_PAGE = 10
ALLOWED_EXT = {"png", "jpg", "jpeg", "gif", "webp", "pdf", "txt", "log", "csv",
               "zip", "doc", "docx", "xls", "xlsx"}
IMAGE_EXT = {"png", "jpg", "jpeg", "gif", "webp"}
MAX_LOGIN_ATTEMPTS, LOGIN_LOCK_SECONDS = 5, 300

DEFAULT_SETTINGS = {
    "org_name": "IT Help Desk",
    "allow_registration": "1",
    # target hours to resolve a ticket, by priority (SLA monitoring)
    "sla_critical": "4", "sla_high": "8", "sla_medium": "24", "sla_low": "72",
}

# status -> statuses it can move to
TRANSITIONS = {
    "open": ["cancelled"],                     # "assigned" happens through the assign action
    "assigned": ["in_progress", "cancelled"],
    "in_progress": ["resolved", "cancelled"],
    "resolved": ["closed", "in_progress"],     # close it, or reopen it
    "closed": ["in_progress"],                 # reopen
    "cancelled": ["open"],                     # reopen
}

PKT = timezone(timedelta(hours=5))  # Pakistan time, used only for display
AVATAR_COLORS = ["#4f46e5", "#7c3aed", "#0891b2", "#059669", "#d97706", "#e11d48", "#2563eb", "#c026d3"]


def now():
    """Current UTC time as a naive datetime (what we store in the DB)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


# ---------- MODELS ----------
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), default="requester")  # requester / technician / admin
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=now)
    last_login = db.Column(db.DateTime, nullable=True)

    @property
    def is_active(self):                                   # used by Flask-Login
        return bool(self.active)


class Ticket(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(20), nullable=False)    # network / hardware / software / account
    priority = db.Column(db.String(20), default="medium")  # low / medium / high / critical
    status = db.Column(db.String(20), default="open")
    requester_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    technician_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=now)
    updated_at = db.Column(db.DateTime, default=now)
    resolved_at = db.Column(db.DateTime, nullable=True)
    closed_at = db.Column(db.DateTime, nullable=True)
    resolution = db.Column(db.Text, nullable=True)
    rating = db.Column(db.Integer, nullable=True)          # requester satisfaction, 1-5
    feedback = db.Column(db.Text, nullable=True)
    requester = db.relationship("User", foreign_keys=[requester_id])
    technician = db.relationship("User", foreign_keys=[technician_id])

    @property
    def is_active(self):
        return self.status in ACTIVE_STATUSES

    @property
    def sla_due(self):
        return self.created_at + timedelta(hours=sla_hours(self.priority))

    @property
    def is_overdue(self):
        return self.is_active and now() > self.sla_due

    @property
    def met_sla(self):
        return self.resolved_at is not None and self.resolved_at <= self.sla_due

    @property
    def sla_percent(self):
        end = self.resolved_at or now()
        total = sla_hours(self.priority) * 3600
        return min(100, max(0, round(100 * (end - self.created_at).total_seconds() / total)))

    @property
    def resolution_hours(self):
        if self.resolved_at is None:
            return None
        return (self.resolved_at - self.created_at).total_seconds() / 3600


class TicketHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(db.Integer, db.ForeignKey("ticket.id"))
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    action = db.Column(db.String(200))
    notes = db.Column(db.Text)
    timestamp = db.Column(db.DateTime, default=now)
    user = db.relationship("User")


class Attachment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(db.Integer, db.ForeignKey("ticket.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    filename = db.Column(db.String(200), nullable=False)    # name shown to users
    stored_name = db.Column(db.String(100), nullable=False) # random name on disk
    size = db.Column(db.Integer, default=0)
    uploaded_at = db.Column(db.DateTime, default=now)
    ticket = db.relationship("Ticket", backref="attachments")
    user = db.relationship("User")

    @property
    def is_image(self):
        return self.filename.rsplit(".", 1)[-1].lower() in IMAGE_EXT


class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    ticket_id = db.Column(db.Integer, db.ForeignKey("ticket.id"), nullable=True)
    message = db.Column(db.String(300), nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=now)


class Setting(db.Model):
    key = db.Column(db.String(50), primary_key=True)
    value = db.Column(db.String(200))


@login_manager.user_loader
def load_user(user_id):
    u = db.session.get(User, int(user_id))
    return u if u and u.active else None   # deactivated users are logged out immediately


# ---------- SETTINGS ----------
def get_settings():
    if "settings" not in g:
        s = dict(DEFAULT_SETTINGS)
        try:
            s.update({r.key: r.value for r in Setting.query.all()})
        except Exception:
            db.session.rollback()
        g.settings = s
    return g.settings


def sla_hours(priority):
    try:
        return max(1, int(get_settings().get("sla_" + priority, 24)))
    except (TypeError, ValueError):
        return 24


def save_settings(values):
    for k, v in values.items():
        row = db.session.get(Setting, k)
        if row:
            row.value = str(v)
        else:
            db.session.add(Setting(key=k, value=str(v)))
    db.session.commit()
    g.pop("settings", None)


# ---------- TEMPLATE HELPERS ----------
@app.template_filter("dt")
def fmt_dt(value, fmt="%d %b %Y, %H:%M"):
    if not value:
        return "-"
    return value.replace(tzinfo=timezone.utc).astimezone(PKT).strftime(fmt)


@app.template_filter("label")
def fmt_label(value):
    return str(value).replace("_", " ").title()


@app.template_filter("hours")
def fmt_hours(value):
    if value is None:
        return "-"
    if value < 1:
        return f"{round(value * 60)} min"
    if value < 48:
        return f"{value:.1f} h"
    return f"{value / 24:.1f} days"


@app.template_filter("ago")
def fmt_ago(value):
    s = (now() - value).total_seconds()
    if s < 60:
        return "just now"
    if s < 3600:
        return f"{int(s // 60)} min ago"
    if s < 86400:
        return f"{int(s // 3600)} h ago"
    return f"{int(s // 86400)} d ago"


@app.template_filter("filesize")
def fmt_filesize(n):
    n = n or 0
    return f"{n / 1024:.0f} KB" if n < 1024 * 1024 else f"{n / 1024 / 1024:.1f} MB"


@app.template_filter("initials")
def initials(name):
    return "".join(p[0] for p in (name or "?").split()[:2]).upper() or "?"


@app.template_filter("avatar_color")
def avatar_color(user_id):
    return AVATAR_COLORS[(user_id or 0) % len(AVATAR_COLORS)]


def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_hex(16)
    return session["_csrf"]


app.jinja_env.globals["csrf_token"] = csrf_token
app.jinja_env.globals["sla_hours"] = sla_hours
app.jinja_env.globals.update(CATEGORIES=CATEGORIES, PRIORITIES=PRIORITIES,
                             STATUSES=STATUSES, ROLES=ROLES)


@app.context_processor
def inject_globals():
    s = get_settings()
    ctx = {"org_name": s["org_name"], "allow_registration": s["allow_registration"] == "1"}
    if current_user.is_authenticated:
        base = Notification.query.filter_by(user_id=current_user.id)
        ctx["unread_count"] = base.filter_by(is_read=False).count()
        ctx["recent_notes"] = base.order_by(Notification.created_at.desc()).limit(6).all()
    return ctx


@app.before_request
def csrf_protect():
    if app.config.get("TESTING"):
        return
    if request.method == "POST":
        token = session.get("_csrf")
        if not token or token != request.form.get("_csrf"):
            abort(400)


@app.after_request
def security_headers(resp):
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "DENY")
    resp.headers.setdefault("Referrer-Policy", "same-origin")
    return resp


@app.errorhandler(400)
@app.errorhandler(403)
@app.errorhandler(404)
@app.errorhandler(413)
def http_error(e):
    return render_template("error.html", code=e.code, message=e.description), e.code


# ---------- ROLE DECORATOR ----------
def role_required(*roles):
    def decorator(f):
        @wraps(f)
        @login_required
        def wrapper(*args, **kwargs):
            if current_user.role not in roles:
                abort(403)
            return f(*args, **kwargs)
        return wrapper
    return decorator


def to_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


@app.route("/health")
def health():
    return {"status": "ok"}


# ---------- AUTH ----------
FAILED_LOGINS = {}   # (ip, email) -> [timestamps]


def locked_out(key):
    cutoff = time.time() - LOGIN_LOCK_SECONDS
    FAILED_LOGINS[key] = [x for x in FAILED_LOGINS.get(key, []) if x > cutoff]
    return len(FAILED_LOGINS[key]) >= MAX_LOGIN_ATTEMPTS


@app.route("/")
def home():
    if not current_user.is_authenticated:
        return redirect(url_for("login"))
    return dashboard()


@app.route("/register", methods=["GET", "POST"])
def register():
    if get_settings()["allow_registration"] != "1":
        flash("Self-registration is turned off. Please ask an administrator for an account.", "warning")
        return redirect(url_for("login"))
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        if not name:
            flash("Please enter your name", "danger")
            return redirect(url_for("register"))
        if len(password) < 6:
            flash("Password must be at least 6 characters", "danger")
            return redirect(url_for("register"))
        if User.query.filter_by(email=email).first():
            flash("Email already registered", "danger")
            return redirect(url_for("register"))
        db.session.add(User(name=name, email=email, role="requester",
                            password_hash=generate_password_hash(password)))
        db.session.commit()
        flash("Account created. Please log in.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        key = (request.remote_addr, email)
        if locked_out(key):
            flash("Too many failed attempts. Please wait a few minutes and try again.", "warning")
            return render_template("login.html"), 429
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, request.form["password"]):
            if not user.active:
                flash("This account has been deactivated. Please contact the administrator.", "danger")
                return render_template("login.html")
            FAILED_LOGINS.pop(key, None)
            login_user(user)
            user.last_login = now()
            db.session.commit()
            nxt = request.args.get("next", "")
            if nxt.startswith("/") and not nxt.startswith(("//", "/\\")):
                return redirect(nxt)
            return redirect(url_for("home"))
        FAILED_LOGINS.setdefault(key, []).append(time.time())
        flash("Wrong email or password", "danger")
    return render_template("login.html")


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))


# ---------- PROFILE ----------
@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if not name:
            flash("Name cannot be empty", "danger")
        else:
            current_user.name = name[:100]
            db.session.commit()
            flash("Profile updated", "success")
        return redirect(url_for("profile"))
    if current_user.role == "requester":
        mine = Ticket.query.filter_by(requester_id=current_user.id)
    elif current_user.role == "technician":
        mine = Ticket.query.filter_by(technician_id=current_user.id)
    else:
        mine = Ticket.query
    counts = {"total": mine.count(),
              "active": mine.filter(Ticket.status.in_(ACTIVE_STATUSES)).count(),
              "done": mine.filter(Ticket.status.in_(["resolved", "closed"])).count()}
    return render_template("profile.html", counts=counts)


@app.route("/profile/password", methods=["POST"])
@login_required
def change_password():
    old, new, again = (request.form.get(k, "") for k in ("old_password", "new_password", "confirm_password"))
    if not check_password_hash(current_user.password_hash, old):
        flash("Current password is wrong", "danger")
    elif len(new) < 6:
        flash("New password must be at least 6 characters", "danger")
    elif new != again:
        flash("New passwords do not match", "danger")
    else:
        current_user.password_hash = generate_password_hash(new)
        db.session.commit()
        flash("Password changed", "success")
    return redirect(url_for("profile"))


# ---------- NOTIFICATIONS ----------
def notify(user_ids, ticket, message):
    """In-app notification for everyone in user_ids except the person doing the action."""
    for uid in {u for u in user_ids if u and u != current_user.id}:
        db.session.add(Notification(user_id=uid, ticket_id=ticket.id, message=message))


def admin_ids():
    return [u.id for u in User.query.filter_by(role="admin", active=True).all()]


@app.route("/notifications")
@login_required
def notifications():
    items = (Notification.query.filter_by(user_id=current_user.id)
             .order_by(Notification.created_at.desc()).limit(60).all())
    return render_template("notifications.html", items=items)


@app.route("/notifications/<int:nid>/go")
@login_required
def notification_go(nid):
    n = db.session.get(Notification, nid)
    if n is None or n.user_id != current_user.id:
        abort(404)
    n.is_read = True
    db.session.commit()
    return redirect(url_for("ticket_detail", ticket_id=n.ticket_id) if n.ticket_id else url_for("notifications"))


@app.route("/notifications/read-all", methods=["POST"])
@login_required
def notifications_read_all():
    Notification.query.filter_by(user_id=current_user.id, is_read=False).update({"is_read": True})
    db.session.commit()
    return redirect(request.referrer or url_for("notifications"))


# ---------- TICKET HELPERS ----------
def log_history(ticket, action, notes=""):
    db.session.add(TicketHistory(ticket_id=ticket.id, user_id=current_user.id,
                                 action=action, notes=notes))


def visible_query():
    """Tickets the current user is allowed to see."""
    q = Ticket.query
    if current_user.role == "requester":
        q = q.filter(Ticket.requester_id == current_user.id)
    elif current_user.role == "technician":
        # own tickets + the unassigned queue
        q = q.filter(or_(Ticket.technician_id == current_user.id,
                         (Ticket.technician_id.is_(None)) & (Ticket.status == "open")))
    return q


def get_ticket(ticket_id):
    t = db.session.get(Ticket, ticket_id)
    if t is None:
        abort(404)
    if current_user.role == "requester" and t.requester_id != current_user.id:
        abort(403)
    if current_user.role == "technician" and t.technician_id not in (None, current_user.id):
        abort(403)
    if current_user.role == "technician" and t.technician_id is None and t.status != "open":
        abort(403)
    return t


def can_work(t):
    """Admin, or the technician the ticket is assigned to."""
    return current_user.role == "admin" or (
        current_user.role == "technician" and t.technician_id == current_user.id)


def allowed_next(t):
    """Statuses the current user may move this ticket to."""
    nxt = TRANSITIONS.get(t.status, [])
    if current_user.role == "admin":
        return nxt
    if current_user.role == "technician" and t.technician_id == current_user.id:
        return [s for s in nxt if s not in ("cancelled", "open")]
    if current_user.role == "requester" and t.requester_id == current_user.id:
        if t.status == "resolved":
            return ["closed", "in_progress"]    # confirm the fix, or reopen
        if t.status in ACTIVE_STATUSES:
            return ["cancelled"]
    return []


def change_status(t, new, notes):
    """Apply a status change. Returns an error message, or None on success."""
    notes = (notes or "").strip()
    old = t.status
    if new not in allowed_next(t):
        return "That status change is not allowed."

    if new == "in_progress" and not t.technician_id:
        new = "open"      # reopening a ticket that never had a technician

    if new == "resolved":
        if not notes:
            return "Resolution details are required to mark a ticket as resolved."
        t.resolution = notes
        t.resolved_at = now()
    elif new == "closed":
        t.closed_at = now()
    elif new == "cancelled":
        if not notes:
            return "Please give a reason for cancelling the ticket."
        t.closed_at = now()
    elif old in ("resolved", "closed", "cancelled"):          # reopening
        if not notes:
            return "Please give a reason for reopening the ticket."
        t.resolved_at = None
        t.closed_at = None
        t.resolution = None
        t.rating = None
        t.feedback = None
        if new == "open":
            t.technician_id = None

    t.status = new
    t.updated_at = now()
    log_history(t, f"Status changed: {old.replace('_', ' ').title()} -> {new.replace('_', ' ').title()}", notes)
    return None


def upload_dir():
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    return app.config["UPLOAD_FOLDER"]


def save_attachment(t, f):
    """Store an uploaded file against a ticket. Returns an error message, or None."""
    if not f or not f.filename:
        return None
    ext = os.path.splitext(f.filename)[1].lstrip(".").lower()
    if ext not in ALLOWED_EXT:
        return f"Files of type '.{ext or '?'}' are not allowed."
    shown = secure_filename(f.filename) or f"attachment.{ext}"
    stored = f"{secrets.token_hex(12)}.{ext}"
    path = os.path.join(upload_dir(), stored)
    f.save(path)
    db.session.add(Attachment(ticket_id=t.id, user_id=current_user.id, filename=shown,
                              stored_name=stored, size=os.path.getsize(path)))
    log_history(t, "Attachment added", shown)
    return None


def least_busy_technician():
    techs = User.query.filter_by(role="technician", active=True).all()
    if not techs:
        return None
    load = dict(db.session.query(Ticket.technician_id, func.count(Ticket.id))
                .filter(Ticket.status.in_(ACTIVE_STATUSES)).group_by(Ticket.technician_id).all())
    return min(techs, key=lambda u: (load.get(u.id, 0), u.name))


# ---------- TICKETS ----------
@app.route("/tickets/new", methods=["GET", "POST"])
@role_required("requester", "admin")
def new_ticket():
    if request.method == "POST":
        title = request.form["title"].strip()
        description = request.form["description"].strip()
        category = request.form["category"]
        priority = request.form["priority"]
        if not title or not description:
            flash("Title and description are required", "danger")
            return redirect(url_for("new_ticket"))
        if category not in CATEGORIES or priority not in PRIORITIES:
            abort(400)
        t = Ticket(title=title[:200], description=description,
                   category=category, priority=priority,
                   requester_id=current_user.id)
        db.session.add(t)
        db.session.commit()
        log_history(t, "Ticket created")
        problem = save_attachment(t, request.files.get("attachment"))
        notify(admin_ids(), t, f"New {priority} ticket #{t.id}: {t.title}")
        db.session.commit()
        flash("Ticket submitted. A technician will pick it up soon.", "success")
        if problem:
            flash(problem + " The ticket was created without the file.", "warning")
        return redirect(url_for("ticket_detail", ticket_id=t.id))
    return render_template("new_ticket.html")


@app.route("/tickets")
@login_required
def tickets_list():
    q = visible_query()

    term = request.args.get("q", "").strip()
    status = request.args.get("status", "")
    priority = request.args.get("priority", "")
    category = request.args.get("category", "")
    assignee = request.args.get("assignee", "")
    sort = request.args.get("sort", "newest")
    overdue = request.args.get("overdue") == "1"

    if term:
        like = f"%{term}%"
        conds = [Ticket.title.ilike(like), Ticket.description.ilike(like)]
        num = term.lstrip("#")
        if num.isdigit():
            conds.append(Ticket.id == int(num))
        q = q.filter(or_(*conds))
    if status in STATUSES:
        q = q.filter(Ticket.status == status)
    if priority in PRIORITIES:
        q = q.filter(Ticket.priority == priority)
    if category in CATEGORIES:
        q = q.filter(Ticket.category == category)
    if current_user.role != "requester":
        if assignee == "unassigned":
            q = q.filter(Ticket.technician_id.is_(None))
        elif assignee.isdigit():
            q = q.filter(Ticket.technician_id == int(assignee))
    if overdue:
        n = now()
        late = [(Ticket.priority == p) & (Ticket.created_at < n - timedelta(hours=sla_hours(p)))
                for p in PRIORITIES]
        q = q.filter(Ticket.status.in_(ACTIVE_STATUSES), or_(*late))

    if sort == "oldest":
        q = q.order_by(Ticket.created_at.asc())
    elif sort == "updated":
        q = q.order_by(Ticket.updated_at.desc())
    elif sort == "priority":
        rank = case({"critical": 0, "high": 1, "medium": 2, "low": 3},
                    value=Ticket.priority, else_=4)
        q = q.order_by(rank, Ticket.created_at.asc())
    else:
        q = q.order_by(Ticket.created_at.desc())

    page = max(to_int(request.args.get("page"), 1), 1)
    pagination = q.paginate(page=page, per_page=PER_PAGE, error_out=False)
    technicians = User.query.filter_by(role="technician").order_by(User.name).all()
    args = {k: v for k, v in request.args.items() if k != "page" and v}
    return render_template("tickets_list.html", pagination=pagination,
                           tickets=pagination.items, technicians=technicians,
                           args=args, filtered=bool(args.keys() - {"sort"}))


@app.route("/tickets/<int:ticket_id>")
@login_required
def ticket_detail(ticket_id):
    t = get_ticket(ticket_id)
    history = (TicketHistory.query.filter_by(ticket_id=t.id)
               .order_by(TicketHistory.timestamp, TicketHistory.id).all())
    technicians = User.query.filter_by(role="technician", active=True).order_by(User.name).all()
    can_rate = (current_user.role == "requester" and t.requester_id == current_user.id
                and t.status in ("resolved", "closed"))
    return render_template("ticket_detail.html", t=t, history=history,
                           technicians=technicians, can_work=can_work(t),
                           allowed=allowed_next(t), can_rate=can_rate)


@app.route("/tickets/<int:ticket_id>/assign", methods=["POST"])
@role_required("admin", "technician")
def assign_ticket(ticket_id):
    t = get_ticket(ticket_id)
    back = redirect(url_for("ticket_detail", ticket_id=t.id))
    if t.status in ("resolved", "closed", "cancelled"):
        flash("Reopen the ticket before assigning it", "warning")
        return back
    if current_user.role == "technician":
        if t.technician_id is not None:
            abort(403)
        tech = current_user
    elif request.form.get("auto") == "1":
        tech = least_busy_technician()
        if tech is None:
            flash("There are no active technicians yet. Create one under Users.", "danger")
            return back
    else:
        tech = db.session.get(User, to_int(request.form.get("technician_id")))
        if tech is None or tech.role != "technician" or not tech.active:
            flash("Please choose a technician", "danger")
            return back
    if t.technician_id == tech.id:
        flash("Ticket is already assigned to that technician", "info")
        return back
    previous = t.technician
    t.technician_id = tech.id
    if t.status == "open":
        t.status = "assigned"
    t.updated_at = now()
    action = f"Assigned to {tech.name}"
    if previous:
        action = f"Reassigned from {previous.name} to {tech.name}"
    log_history(t, action)
    notify([tech.id], t, f"Ticket #{t.id} was assigned to you: {t.title}")
    notify([t.requester_id], t, f"Ticket #{t.id} is now handled by {tech.name}")
    db.session.commit()
    flash(action, "success")
    return back


@app.route("/tickets/<int:ticket_id>/status", methods=["POST"])
@login_required
def update_status(ticket_id):
    t = get_ticket(ticket_id)
    old = t.status
    error = change_status(t, request.form.get("new_status", ""), request.form.get("notes"))
    if error:
        db.session.rollback()
        flash(error, "danger")
    else:
        msg = f"Ticket #{t.id} is now {t.status.replace('_', ' ')}: {t.title}"
        notify([t.requester_id, t.technician_id], t, msg)
        if t.status in ("cancelled",) or (old in ("resolved", "closed") and t.status == "in_progress"):
            notify(admin_ids(), t, msg)
        db.session.commit()
        flash("Status updated", "success")
    return redirect(url_for("ticket_detail", ticket_id=t.id))


@app.route("/tickets/<int:ticket_id>/priority", methods=["POST"])
@role_required("admin", "technician")
def update_priority(ticket_id):
    t = get_ticket(ticket_id)
    if not can_work(t):
        abort(403)
    new = request.form.get("priority", "")
    if new not in PRIORITIES:
        abort(400)
    if new != t.priority and t.is_active:
        old = t.priority
        t.priority = new
        t.updated_at = now()
        log_history(t, f"Priority changed: {old.title()} -> {new.title()}",
                    request.form.get("notes", "").strip())
        notify([t.requester_id], t, f"Priority of ticket #{t.id} changed to {new}")
        db.session.commit()
        flash("Priority updated", "success")
    return redirect(url_for("ticket_detail", ticket_id=t.id))


@app.route("/tickets/<int:ticket_id>/note", methods=["POST"])
@login_required
def add_note(ticket_id):
    t = get_ticket(ticket_id)
    notes = request.form.get("notes", "").strip()
    kind = request.form.get("kind", "comment")
    upload = request.files.get("attachment")
    has_file = bool(upload and upload.filename)
    if t.status in ("closed", "cancelled"):
        flash("This ticket is finished. Reopen it to add more notes.", "warning")
    elif not notes and not has_file:
        flash("Please write something or attach a file first", "danger")
    else:
        if notes:
            # only the assigned technician / admin can log troubleshooting steps
            action = "Troubleshooting step" if (kind == "troubleshooting" and can_work(t)) else "Comment"
            log_history(t, action, notes)
        problem = save_attachment(t, upload)
        t.updated_at = now()
        if current_user.id == t.requester_id:
            notify([t.technician_id] if t.technician_id else admin_ids(), t,
                   f"{current_user.name} added to ticket #{t.id}")
        else:
            notify([t.requester_id], t, f"New update on your ticket #{t.id}: {t.title}")
        db.session.commit()
        flash(problem or "Added to ticket history", "danger" if problem else "success")
    return redirect(url_for("ticket_detail", ticket_id=t.id))


@app.route("/tickets/<int:ticket_id>/rate", methods=["POST"])
@role_required("requester")
def rate_ticket(ticket_id):
    t = get_ticket(ticket_id)
    rating = to_int(request.form.get("rating"))
    if t.requester_id != current_user.id or t.status not in ("resolved", "closed"):
        abort(403)
    if rating < 1 or rating > 5:
        flash("Please pick a rating from 1 to 5 stars", "danger")
    else:
        t.rating = rating
        t.feedback = request.form.get("feedback", "").strip() or None
        log_history(t, f"Rated the service {rating}/5", t.feedback or "")
        notify([t.technician_id], t, f"Ticket #{t.id} was rated {rating}/5")
        db.session.commit()
        flash("Thank you for your feedback!", "success")
    return redirect(url_for("ticket_detail", ticket_id=t.id))


@app.route("/attachments/<int:att_id>")
@login_required
def download_attachment(att_id):
    a = db.session.get(Attachment, att_id)
    if a is None:
        abort(404)
    get_ticket(a.ticket_id)   # same access rules as the ticket itself
    inline = request.args.get("inline") == "1" and a.is_image
    return send_from_directory(upload_dir(), a.stored_name, as_attachment=not inline,
                               download_name=a.filename)


# ---------- DASHBOARD ----------
def count_by(rows, key, values):
    counts = {v: 0 for v in values}
    for r in rows:
        counts[getattr(r, key)] = counts.get(getattr(r, key), 0) + 1
    return counts


def dashboard():
    tickets = visible_query().all()
    stats = {
        "total": len(tickets),
        "active": sum(1 for t in tickets if t.is_active),
        "overdue": sum(1 for t in tickets if t.is_overdue),
        "by_status": count_by(tickets, "status", STATUSES),
        "by_priority": count_by(tickets, "priority", PRIORITIES),
        "by_category": count_by(tickets, "category", CATEGORIES),
    }
    recent = visible_query().order_by(Ticket.updated_at.desc()).limit(6).all()
    extra = {}
    if current_user.role in ("admin", "technician"):
        extra["unassigned"] = Ticket.query.filter(Ticket.technician_id.is_(None),
                                                  Ticket.status == "open").count()
    if current_user.role == "technician":
        mine = [t for t in tickets if t.technician_id == current_user.id and t.is_active]
        mine.sort(key=lambda t: t.sla_due)
        extra["my_active"] = mine
        extra["my_resolved"] = sum(1 for t in tickets
                                   if t.technician_id == current_user.id and t.resolved_at)
        rated = [t.rating for t in tickets if t.technician_id == current_user.id and t.rating]
        extra["my_rating"] = round(sum(rated) / len(rated), 1) if rated else None
    return render_template("dashboard.html", stats=stats, recent=recent, **extra)


# ---------- REPORTS (admin) ----------
def build_report():
    tickets = Ticket.query.all()
    techs = User.query.filter_by(role="technician").order_by(User.name).all()
    resolved = [t for t in tickets if t.resolved_at]
    hours = [t.resolution_hours for t in resolved]
    met = sum(1 for t in resolved if t.met_sla)
    ratings = [t.rating for t in tickets if t.rating]

    per_tech = []
    for u in techs:
        mine = [t for t in tickets if t.technician_id == u.id]
        done = [t for t in mine if t.resolved_at]
        rated = [t.rating for t in mine if t.rating]
        per_tech.append({
            "name": u.name, "id": u.id,
            "assigned": len(mine),
            "active": sum(1 for t in mine if t.is_active),
            "resolved": len(done),
            "avg_hours": (sum(t.resolution_hours for t in done) / len(done)) if done else None,
            "sla_pct": round(100 * sum(1 for t in done if t.met_sla) / len(done)) if done else None,
            "rating": round(sum(rated) / len(rated), 1) if rated else None,
        })

    # tickets created per day for the last 7 days (shown in Pakistan time)
    today = datetime.now(PKT).date()
    days = [today - timedelta(days=i) for i in range(6, -1, -1)]
    per_day = {d: 0 for d in days}
    for t in tickets:
        d = t.created_at.replace(tzinfo=timezone.utc).astimezone(PKT).date()
        if d in per_day:
            per_day[d] += 1

    return {
        "total": len(tickets),
        "active": sum(1 for t in tickets if t.is_active),
        "unassigned": sum(1 for t in tickets if t.technician_id is None and t.status == "open"),
        "overdue": sum(1 for t in tickets if t.is_overdue),
        "resolved": len(resolved),
        "avg_hours": (sum(hours) / len(hours)) if hours else None,
        "sla_pct": round(100 * met / len(resolved)) if resolved else None,
        "avg_rating": round(sum(ratings) / len(ratings), 1) if ratings else None,
        "rating_count": len(ratings),
        "by_status": count_by(tickets, "status", STATUSES),
        "by_priority": count_by(tickets, "priority", PRIORITIES),
        "by_category": count_by(tickets, "category", CATEGORIES),
        "per_tech": per_tech,
        "per_day": [(d.strftime("%a %d"), n) for d, n in per_day.items()],
        "overdue_list": sorted([t for t in tickets if t.is_overdue], key=lambda t: t.sla_due),
    }


@app.route("/reports")
@role_required("admin")
def reports():
    return render_template("reports.html", r=build_report())


@app.route("/reports/export.csv")
@role_required("admin")
def export_csv():
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["ID", "Title", "Category", "Priority", "Status", "Requester", "Technician",
                "Created (PKT)", "Resolved (PKT)", "Resolution hours", "SLA met", "Rating"])
    for t in Ticket.query.order_by(Ticket.id).all():
        w.writerow([t.id, t.title, t.category, t.priority, t.status, t.requester.name,
                    t.technician.name if t.technician else "",
                    fmt_dt(t.created_at, "%Y-%m-%d %H:%M"), fmt_dt(t.resolved_at, "%Y-%m-%d %H:%M"),
                    f"{t.resolution_hours:.2f}" if t.resolved_at else "",
                    ("yes" if t.met_sla else "no") if t.resolved_at else "",
                    t.rating or ""])
    return Response(out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=tickets.csv"})


# ---------- USER MANAGEMENT + SETTINGS (admin) ----------
@app.route("/admin/users", methods=["GET", "POST"])
@role_required("admin")
def admin_users():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        role = request.form["role"]
        if not name or role not in ROLES:
            flash("Please fill in all fields", "danger")
        elif len(password) < 6:
            flash("Password must be at least 6 characters", "danger")
        elif User.query.filter_by(email=email).first():
            flash("Email already registered", "danger")
        else:
            db.session.add(User(name=name, email=email, role=role,
                                password_hash=generate_password_hash(password)))
            db.session.commit()
            flash(f"{role.title()} account created for {name}", "success")
        return redirect(url_for("admin_users"))
    users = User.query.order_by(User.role, User.name).all()
    requested = dict(db.session.query(Ticket.requester_id, func.count(Ticket.id))
                     .group_by(Ticket.requester_id).all())
    assigned = dict(db.session.query(Ticket.technician_id, func.count(Ticket.id))
                    .group_by(Ticket.technician_id).all())
    return render_template("admin_users.html", users=users,
                           requested=requested, assigned=assigned)


def get_other_user(user_id):
    u = db.session.get(User, user_id)
    if u is None:
        abort(404)
    return u


def stranded_tickets(user):
    """Active tickets still assigned to a user (used to warn the admin after a role change / deactivation)."""
    return Ticket.query.filter(Ticket.technician_id == user.id,
                               Ticket.status.in_(ACTIVE_STATUSES)).count()


@app.route("/admin/users/<int:user_id>/role", methods=["POST"])
@role_required("admin")
def change_role(user_id):
    u = get_other_user(user_id)
    role = request.form.get("role", "")
    if role not in ROLES:
        abort(400)
    if u.id == current_user.id:
        flash("You cannot change your own role", "warning")
    else:
        u.role = role
        db.session.commit()
        flash(f"{u.name} is now a {role}", "success")
        left = stranded_tickets(u) if role != "technician" else 0
        if left:
            flash(f"{u.name} still has {left} active ticket(s) assigned. Please reassign them.", "warning")
    return redirect(url_for("admin_users"))


@app.route("/admin/users/<int:user_id>/active", methods=["POST"])
@role_required("admin")
def toggle_user(user_id):
    u = get_other_user(user_id)
    if u.id == current_user.id:
        flash("You cannot deactivate your own account", "warning")
    else:
        u.active = not u.active
        db.session.commit()
        flash(f"{u.name} was {'activated' if u.active else 'deactivated'}", "success")
        left = stranded_tickets(u) if not u.active else 0
        if left:
            flash(f"{u.name} still has {left} active ticket(s) assigned. Please reassign them.", "warning")
    return redirect(url_for("admin_users"))


@app.route("/admin/users/<int:user_id>/password", methods=["POST"])
@role_required("admin")
def reset_password(user_id):
    u = get_other_user(user_id)
    password = request.form.get("password", "")
    if len(password) < 6:
        flash("Password must be at least 6 characters", "danger")
    else:
        u.password_hash = generate_password_hash(password)
        db.session.commit()
        flash(f"Password reset for {u.name}", "success")
    return redirect(url_for("admin_users"))


@app.route("/admin/settings", methods=["GET", "POST"])
@role_required("admin")
def admin_settings():
    if request.method == "POST":
        org = request.form.get("org_name", "").strip()[:60]
        values = {"allow_registration": "1" if request.form.get("allow_registration") else "0"}
        errors = []
        if not org:
            errors.append("Organisation name cannot be empty.")
        else:
            values["org_name"] = org
        for p in PRIORITIES:
            hrs = to_int(request.form.get("sla_" + p), -1)
            if hrs < 1 or hrs > 720:
                errors.append(f"SLA hours for {p} must be between 1 and 720.")
            else:
                values["sla_" + p] = hrs
        if errors:
            for e in errors:
                flash(e, "danger")
        else:
            save_settings(values)
            flash("Settings saved", "success")
        return redirect(url_for("admin_settings"))
    return render_template("admin_settings.html", s=get_settings())


# ---------- CREATE / UPGRADE DB + DEFAULT ADMIN ----------
NEW_COLUMNS = {   # columns added after the first version, so an existing helpdesk.db keeps working
    "ticket": [("resolution", "TEXT"), ("resolved_at", "DATETIME"),
               ("rating", "INTEGER"), ("feedback", "TEXT")],
    "user": [("active", "BOOLEAN DEFAULT 1"), ("created_at", "DATETIME"), ("last_login", "DATETIME")],
}


def upgrade_db():
    insp = inspect(db.engine)
    with db.engine.begin() as conn:
        for table, cols in NEW_COLUMNS.items():
            have = {c["name"] for c in insp.get_columns(table)}
            for name, ddl in cols:
                if name not in have:
                    conn.execute(text(f'ALTER TABLE "{table}" ADD COLUMN {name} {ddl}'))
        conn.execute(text('UPDATE "user" SET active = 1 WHERE active IS NULL'))


with app.app_context():
    db.create_all()
    upgrade_db()
    if not User.query.filter_by(email="admin@helpdesk.com").first():
        db.session.add(User(name="Admin", email="admin@helpdesk.com",
                            password_hash=generate_password_hash("admin123"),
                            role="admin"))
        db.session.commit()
if __name__ == "__main__":
    import threading
    import webbrowser

    cert = os.path.join(os.path.dirname(__file__), "certs", "cert.pem")
    key = os.path.join(os.path.dirname(__file__), "certs", "key.pem")
    want_https = os.environ.get("HELPDESK_HTTPS", "1") != "0"
    ssl_ctx = (cert, key) if want_https and os.path.exists(cert) and os.path.exists(key) else None
    app.config["SESSION_COOKIE_SECURE"] = bool(ssl_ctx)
    host = os.environ.get("HELPDESK_HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("HELPDESK_DEBUG") == "1"

    if os.environ.get("WERKZEUG_RUN_MAIN") != "true" and not os.environ.get("HELPDESK_NO_BROWSER"):
        scheme = "https" if ssl_ctx else "http"
        threading.Timer(1.5, webbrowser.open, args=(f"{scheme}://127.0.0.1:{port}",)).start()

    if ssl_ctx:
        from cheroot.wsgi import Server
        from cheroot.ssl.builtin import BuiltinSSLAdapter
        server = Server((host, port), app)
        server.ssl_adapter = BuiltinSSLAdapter(cert, key)
        print(f"Running on https://127.0.0.1:{port} and https://<your-PC-IP>:{port}")
        try:
            server.start()
        except KeyboardInterrupt:
            server.stop()
    else:
        app.run(host=host, port=port, debug=debug, threaded=True)