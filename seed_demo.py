"""Fill the database with demo users and tickets (handy for screenshots and demos).

Run once from the project folder:   python seed_demo.py
Demo logins (demo-only passwords):
    admin@helpdesk.com   / admin123   (admin)
    ali@helpdesk.com     / tech123    (technician)
    sara@helpdesk.com    / tech123    (technician)
    maryam@example.com   / user123    (requester)
    bilal@example.com     / user123    (requester)
    hamza@example.com    / user123    (requester)
"""
from datetime import timedelta
from werkzeug.security import generate_password_hash
from app import app, db, User, Ticket, TicketHistory, Notification, now

USERS = [
    ("Ali Raza", "ali@helpdesk.com", "tech123", "technician"),
    ("Sara Khan", "sara@helpdesk.com", "tech123", "technician"),
    ("Maryam Tariq", "maryam@example.com", "user123", "requester"),
    ("Bilal Ahmed", "bilal@example.com", "user123", "requester"),
    ("Hamza Malik", "hamza@example.com", "user123", "requester"),
]

# title, description, category, priority, requester, technician, status, hours_ago, resolution, rating
TICKETS = [
    ("Cannot connect to campus Wi-Fi", "Laptop shows 'No internet' on the lab Wi-Fi since this morning.",
     "network", "high", "maryam@example.com", "ali@helpdesk.com", "in_progress", 3, None, None),
    ("Install MATLAB on lab PC", "Need MATLAB installed for the AI lab sessions.",
     "software", "medium", "bilal@example.com", "sara@helpdesk.com", "resolved", 30,
     "Installed MATLAB R2024a and activated the campus licence.", None),
    ("Keyboard not working", "Several keys on PC-14 do not respond.",
     "hardware", "low", "maryam@example.com", None, "open", 5, None, None),
    ("Locked out of student portal", "Password reset email never arrives.",
     "account", "critical", "bilal@example.com", "ali@helpdesk.com", "assigned", 6, None, None),
    ("Printer offline in Block B", "Printer shows offline for everyone on the floor.",
     "hardware", "medium", "maryam@example.com", "sara@helpdesk.com", "closed", 70,
     "Replaced the faulty network cable and reset the printer IP.", 5),
    ("VPN keeps disconnecting", "VPN drops every few minutes when working from home.",
     "network", "high", "bilal@example.com", None, "open", 20, None, None),
    ("Switch port flapping in lab 3", "Workstations in lab 3 lose connection for a few seconds every hour.",
     "network", "critical", "hamza@example.com", "ali@helpdesk.com", "closed", 100,
     "Replaced a damaged patch cable on port 12 and updated the switch firmware.", 4),
    ("Outlook asks for password again and again", "Mail client keeps prompting for credentials.",
     "software", "medium", "hamza@example.com", "sara@helpdesk.com", "closed", 52,
     "Rebuilt the mail profile and cleared the stored credentials.", 5),
    ("Projector has no signal", "HDMI input shows no signal in classroom 5.",
     "hardware", "high", "maryam@example.com", "ali@helpdesk.com", "resolved", 14,
     "HDMI cable was loose inside the wall plate; re-seated and tested.", None),
    ("Need access to the shared drive", "Please add me to the AI project shared folder.",
     "account", "low", "hamza@example.com", "sara@helpdesk.com", "closed", 120,
     "Added to the AI-Project security group.", 3),
    ("Slow internet in hostel", "Speeds drop to almost nothing in the evening.",
     "network", "medium", "bilal@example.com", None, "cancelled", 40, None, None),
    ("Blue screen when starting PC", "PC restarts with a blue screen every time I open the browser.",
     "hardware", "high", "hamza@example.com", None, "open", 2, None, None),
]

with app.app_context():
    if User.query.filter_by(email="ali@helpdesk.com").first():
        print("Demo data already exists - nothing to do.")
        raise SystemExit

    for name, email, pw, role in USERS:
        db.session.add(User(name=name, email=email, role=role,
                            password_hash=generate_password_hash(pw)))
    db.session.commit()
    by_email = {u.email: u for u in User.query.all()}
    admin = by_email["admin@helpdesk.com"]

    for title, desc, cat, pri, req, tech, status, ago, resolution, rating in TICKETS:
        created = now() - timedelta(hours=ago)
        t = Ticket(title=title, description=desc, category=cat, priority=pri, status=status,
                   requester_id=by_email[req].id, created_at=created, updated_at=created,
                   technician_id=by_email[tech].id if tech else None)
        db.session.add(t)
        db.session.commit()

        def log(user, action, notes="", minutes=0):
            db.session.add(TicketHistory(ticket_id=t.id, user_id=user.id, action=action,
                                         notes=notes, timestamp=created + timedelta(minutes=minutes)))

        log(by_email[req], "Ticket created")
        if tech:
            log(admin, f"Assigned to {by_email[tech].name}", minutes=10)
        if status in ("in_progress", "resolved", "closed"):
            log(by_email[tech], "Status changed: Assigned -> In Progress", minutes=25)
            log(by_email[tech], "Troubleshooting step", "Checked the basic settings and restarted the device.", minutes=40)
        if resolution:
            t.resolution = resolution
            t.resolved_at = created + timedelta(hours=min(max(ago - 1, 1), 6))
            log(by_email[tech], "Status changed: In Progress -> Resolved", resolution, minutes=300)
        if status == "closed":
            t.closed_at = t.resolved_at + timedelta(hours=2)
            log(by_email[req], "Status changed: Resolved -> Closed", "Confirmed fixed, thanks.", minutes=420)
        if rating:
            t.rating = rating
            t.feedback = "Quick and helpful, thank you!" if rating >= 4 else "Fixed, but it took a while."
            log(by_email[req], f"Rated the service {rating}/5", t.feedback, minutes=430)
        if status == "cancelled":
            t.closed_at = created + timedelta(hours=3)
            log(by_email[req], "Status changed: Open -> Cancelled", "Problem went away by itself.", minutes=180)
        t.updated_at = now() - timedelta(hours=max(ago - 2, 0))
        db.session.commit()

    # a few notifications so the bell isn't empty
    first = Ticket.query.first()
    for email, msg in [("ali@helpdesk.com", "Ticket #1 was assigned to you: Cannot connect to campus Wi-Fi"),
                       ("admin@helpdesk.com", "New high ticket #12: Blue screen when starting PC"),
                       ("maryam@example.com", "Ticket #9 is now resolved: Projector has no signal")]:
        db.session.add(Notification(user_id=by_email[email].id, ticket_id=first.id, message=msg))
    db.session.commit()
    print("Demo users and tickets created.")
