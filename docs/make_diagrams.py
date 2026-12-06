"""Regenerates the PNG diagrams used in the report and presentation (needs matplotlib)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

NAVY, BLUE, TEAL, LIGHT, INK, AMBER = "#0F2A47", "#2563EB", "#0D9488", "#EEF4FB", "#1E293B", "#F59E0B"
OUT = "diagrams/"

def box(ax, x, y, w, h, title, lines=(), head=NAVY, fs=9):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc="white", ec=head, lw=1.6))
    ax.add_patch(FancyBboxPatch((x, y + h - 0.42), w, 0.42, boxstyle="round,pad=0.02,rounding_size=0.08", fc=head, ec=head))
    ax.text(x + w / 2, y + h - 0.21, title, ha="center", va="center", color="white", fontsize=fs + 1, fontweight="bold")
    for i, l in enumerate(lines):
        ax.text(x + 0.12, y + h - 0.68 - i * 0.27, l, ha="left", va="center", fontsize=fs - 1, color=INK, family="monospace")

def arrow(ax, p, q, text="", style="-|>", color=INK, rad=0.0):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=14, lw=1.4, color=color,
                                 connectionstyle=f"arc3,rad={rad}"))
    if text:
        ax.text((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + 0.14, text, ha="center", fontsize=8, color=color, fontweight="bold",
                bbox=dict(fc="white", ec="none", pad=1))

# ---------- ER diagram ----------
fig, ax = plt.subplots(figsize=(13, 7.6)); ax.set_xlim(0, 13); ax.set_ylim(0, 7.6); ax.axis("off")
box(ax, 0.3, 3.0, 3.3, 3.1, "user", ["PK id", "name", "email (unique)", "password_hash", "role", "active", "created_at", "last_login"], NAVY)
box(ax, 5.0, 2.1, 3.3, 4.9, "ticket", ["PK id", "title", "description", "category", "priority", "status",
    "FK requester_id", "FK technician_id", "created_at / updated_at", "resolved_at / closed_at", "resolution",
    "rating / feedback"], BLUE)
box(ax, 9.7, 4.9, 3.1, 2.3, "ticket_history", ["PK id", "FK ticket_id", "FK user_id", "action", "notes", "timestamp"], TEAL)
box(ax, 9.7, 2.4, 3.1, 2.3, "attachment", ["PK id", "FK ticket_id", "FK user_id", "filename", "stored_name", "size"], TEAL)
box(ax, 9.7, 0.1, 3.1, 2.1, "notification", ["PK id", "FK user_id", "FK ticket_id", "message", "is_read"], AMBER)
box(ax, 0.3, 0.3, 3.3, 1.5, "setting", ["PK key", "value  (SLA hours,", "org name, registration)"], "#64748B")
arrow(ax, (3.6, 5.2), (5.0, 5.6), "1 requester : N", style="-|>")
arrow(ax, (3.6, 4.0), (5.0, 4.4), "1 technician : N", style="-|>")
arrow(ax, (8.3, 6.2), (9.7, 6.2), "1 : N")
arrow(ax, (8.3, 3.6), (9.7, 3.6), "1 : N")
arrow(ax, (8.3, 2.5), (9.7, 1.3), "1 : N")
arrow(ax, (3.6, 3.4), (9.7, 0.9), "", rad=0.3, color=AMBER)
ax.text(6.6, 0.95, "1 : N (recipient)", ha="center", fontsize=8, color=AMBER, fontweight="bold", bbox=dict(fc="white", ec="none", pad=1))
ax.text(6.5, -0.2, "Entity-relationship diagram: IT Help Desk database (SQLite)", ha="center", fontsize=11, fontweight="bold", color=NAVY)
fig.savefig(OUT + "er_diagram.png", dpi=170, bbox_inches="tight", facecolor="white"); plt.close(fig)

# ---------- Architecture ----------
fig, ax = plt.subplots(figsize=(13, 6.6)); ax.set_xlim(0, 13); ax.set_ylim(0, 6.6); ax.axis("off")
def layer(x, y, w, h, title, items, color):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.1", fc=LIGHT, ec=color, lw=2))
    ax.text(x + w / 2, y + h - 0.35, title, ha="center", fontsize=12, fontweight="bold", color=color)
    for i, t in enumerate(items):
        ax.text(x + w / 2, y + h - 0.85 - i * 0.42, t, ha="center", fontsize=9.5, color=INK)
layer(0.3, 1.2, 3.0, 4.6, "Presentation layer", ["Browser (any device)", "Bootstrap 5 + Icons", "Chart.js dashboards", "Jinja2 templates", "Light / dark theme"], BLUE)
layer(4.2, 1.2, 4.6, 4.6, "Application layer (Flask)", ["Authentication + sessions (Flask-Login)", "CSRF protection, login lockout", "Role-based access control", "Ticket workflow / transitions", "Assignment + auto-assign", "SLA + overdue logic", "Reports + CSV export", "Notifications"], NAVY)
layer(9.7, 1.2, 3.0, 4.6, "Data layer", ["SQLite via SQLAlchemy ORM", "user, ticket, ticket_history", "attachment, notification", "setting", "instance/uploads (files)"], TEAL)
arrow(ax, (3.3, 3.5), (4.2, 3.5), "HTTP", style="<|-|>"); arrow(ax, (8.8, 3.5), (9.7, 3.5), "ORM", style="<|-|>")
for i, (t, c) in enumerate([("Requester", TEAL), ("Technician", BLUE), ("Administrator", NAVY)]):
    ax.add_patch(FancyBboxPatch((0.8 + i * 4.2, 0.2), 3.2, 0.6, boxstyle="round,pad=0.02,rounding_size=0.15", fc=c, ec=c))
    ax.text(2.4 + i * 4.2, 0.5, t, ha="center", va="center", color="white", fontweight="bold")
ax.text(6.5, 6.25, "System architecture (three-tier)", ha="center", fontsize=13, fontweight="bold", color=NAVY)
fig.savefig(OUT + "architecture.png", dpi=170, bbox_inches="tight", facecolor="white"); plt.close(fig)

# ---------- Lifecycle ----------
fig, ax = plt.subplots(figsize=(13, 4.4)); ax.set_xlim(0, 14.5); ax.set_ylim(0, 4.4); ax.axis("off")
S = {"Open": (0.4, 2.7, BLUE), "Assigned": (3.0, 2.7, BLUE), "In Progress": (5.6, 2.7, TEAL), "Resolved": (8.2, 2.7, TEAL), "Closed": (10.8, 2.7, NAVY), "Cancelled": (5.6, 0.5, "#B91C1C")}
for n, (x, y, c) in S.items():
    ax.add_patch(FancyBboxPatch((x, y), 1.9, 0.8, boxstyle="round,pad=0.02,rounding_size=0.2", fc=c, ec=c))
    ax.text(x + 0.95, y + 0.4, n, ha="center", va="center", color="white", fontweight="bold", fontsize=11)
for a, b in [("Open", "Assigned"), ("Assigned", "In Progress"), ("In Progress", "Resolved"), ("Resolved", "Closed")]:
    arrow(ax, (S[a][0] + 1.9, 3.1), (S[b][0], 3.1))
arrow(ax, (9.1, 2.7), (7.3, 3.0), "", rad=-0.55, color="#64748B")
ax.text(8.6, 1.95, "reopen (needs reason)", fontsize=8.5, color="#64748B", ha="center")
arrow(ax, (1.35, 2.7), (5.6, 0.9), "", rad=0.2, color="#B91C1C")
ax.text(2.6, 1.35, "cancel (from Open, Assigned or In Progress)", fontsize=8.5, color="#B91C1C", fontweight="bold")
ax.text(7.9, 0.9, "Resolving requires resolution details. Technician/admin resolves; requester/admin closes.\nAdmin can reopen a cancelled ticket. Every step is written to ticket_history.", fontsize=8.5, color=INK, va="center")
ax.text(7.2, 4.3, "Ticket status life cycle", ha="center", fontsize=13, fontweight="bold", color=NAVY)
fig.savefig(OUT + "lifecycle.png", dpi=170, bbox_inches="tight", facecolor="white"); plt.close(fig)
print("done")
