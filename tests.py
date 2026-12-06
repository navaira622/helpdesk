"""Automated test cases for the IT Help Desk.   Run:  python -m unittest tests -v"""
import io
import os
import tempfile
import unittest

_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp.close()
os.environ["HELPDESK_DB"] = "sqlite:///" + _tmp.name.replace("\\", "/")
os.environ["HELPDESK_UPLOADS"] = tempfile.mkdtemp()

from app import (app, db, User, Ticket, TicketHistory, Notification, Attachment,  # noqa: E402
                 FAILED_LOGINS)
from werkzeug.security import generate_password_hash  # noqa: E402

app.config["TESTING"] = True


def make_user(name, email, role, password="pass123"):
    u = User(name=name, email=email, role=role, password_hash=generate_password_hash(password))
    db.session.add(u)
    db.session.commit()
    return u.id


class HelpDeskTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with app.app_context():
            db.drop_all()
            db.create_all()
            make_user("Admin", "admin@helpdesk.com", "admin")
            cls.tech_id = make_user("Ali Tech", "ali@test.com", "technician")
            cls.other_tech_id = make_user("Other Tech", "other@test.com", "technician")
            cls.maryam_id = make_user("Maryam", "maryam@test.com", "requester")
            make_user("Bilal", "bilal@test.com", "requester")

    def client_for(self, email, password="pass123"):
        c = app.test_client()
        r = c.post("/login", data={"email": email, "password": password})
        self.assertEqual(r.status_code, 302)
        return c

    def ticket(self, tid=1):
        with app.app_context():
            return db.session.get(Ticket, tid)

    # ---- the full life cycle: create -> assign -> work -> resolve -> close ----
    def test_01_create_ticket(self):
        c = self.client_for("maryam@test.com")
        r = c.post("/tickets/new", data={"title": "Wi-Fi down", "description": "No signal in lab 3",
                                          "category": "network", "priority": "high"})
        self.assertEqual(r.status_code, 302)
        t = self.ticket()
        self.assertEqual((t.status, t.priority, t.category), ("open", "high", "network"))
        with app.app_context():
            self.assertEqual(TicketHistory.query.filter_by(ticket_id=1).first().action, "Ticket created")
            # the admin gets notified about the new ticket
            self.assertTrue(Notification.query.filter_by(ticket_id=1).filter(
                Notification.message.like("New high ticket%")).count() >= 1)

    def test_02_admin_assigns_ticket(self):
        c = self.client_for("admin@helpdesk.com")
        c.post("/tickets/1/assign", data={"technician_id": self.tech_id})
        t = self.ticket()
        self.assertEqual((t.status, t.technician_id), ("assigned", self.tech_id))
        with app.app_context():   # technician and requester are notified
            self.assertEqual(Notification.query.filter_by(user_id=self.tech_id, ticket_id=1).count(), 1)
            self.assertEqual(Notification.query.filter_by(user_id=self.maryam_id, ticket_id=1).count(), 1)

    def test_03_technician_updates_status_and_logs_steps(self):
        c = self.client_for("ali@test.com")
        c.post("/tickets/1/status", data={"new_status": "in_progress"})
        c.post("/tickets/1/note", data={"kind": "troubleshooting", "notes": "Restarted the access point"})
        self.assertEqual(self.ticket().status, "in_progress")
        with app.app_context():
            actions = [h.action for h in TicketHistory.query.filter_by(ticket_id=1)]
        self.assertIn("Troubleshooting step", actions)

    def test_04_resolving_needs_resolution_details(self):
        c = self.client_for("ali@test.com")
        c.post("/tickets/1/status", data={"new_status": "resolved", "notes": ""})
        self.assertEqual(self.ticket().status, "in_progress")          # rejected
        c.post("/tickets/1/status", data={"new_status": "resolved", "notes": "Replaced faulty access point"})
        t = self.ticket()
        self.assertEqual((t.status, t.resolution), ("resolved", "Replaced faulty access point"))
        self.assertIsNotNone(t.resolved_at)

    def test_05_requester_rates_and_closes_ticket(self):
        c = self.client_for("maryam@test.com")
        c.post("/tickets/1/rate", data={"rating": "5", "feedback": "Great"})
        c.post("/tickets/1/status", data={"new_status": "closed", "notes": "Works now"})
        t = self.ticket()
        self.assertEqual((t.status, t.rating), ("closed", 5))
        self.assertIsNotNone(t.closed_at)

    # ---- access control ----
    def test_06_requester_cannot_see_other_requesters_ticket(self):
        c = self.client_for("bilal@test.com")
        self.assertEqual(c.get("/tickets/1").status_code, 403)

    def test_07_only_admin_sees_reports_users_and_settings(self):
        for email in ("maryam@test.com", "ali@test.com"):
            c = self.client_for(email)
            for page in ("/reports", "/admin/users", "/admin/settings"):
                self.assertEqual(c.get(page).status_code, 403)
        c = self.client_for("admin@helpdesk.com")
        for page in ("/reports", "/admin/users", "/admin/settings", "/profile", "/notifications"):
            self.assertEqual(c.get(page).status_code, 200)
        self.assertIn(b"Wi-Fi down", c.get("/reports/export.csv").data)

    # ---- search, filters, queue ----
    def test_08_search_and_filters(self):
        c = self.client_for("bilal@test.com")
        c.post("/tickets/new", data={"title": "Install Office", "description": "Need Word",
                                      "category": "software", "priority": "low"})
        with app.app_context():
            tid = Ticket.query.filter_by(title="Install Office").first().id
        c.post("/tickets/new", data={"title": "Laptop screen cracked", "description": "Hardware fault",
                                      "category": "hardware", "priority": "medium"})
        self.assertIn(b"Install Office", c.get("/tickets?q=office").data)
        self.assertNotIn(b"Laptop screen cracked", c.get("/tickets?q=office").data)
        self.assertIn(b"Laptop screen cracked", c.get("/tickets?category=hardware").data)
        self.assertNotIn(b"Install Office", c.get("/tickets?category=hardware").data)
        self.assertIn(b"Install Office", c.get(f"/tickets?q={tid}").data)
        self.assertIn(b"No tickets found", c.get("/tickets?priority=critical").data)

    def test_09_technician_can_claim_unassigned_ticket(self):
        c = self.client_for("other@test.com")
        with app.app_context():
            tid = Ticket.query.filter_by(title="Install Office").first().id
        c.post(f"/tickets/{tid}/assign")
        with app.app_context():
            t = db.session.get(Ticket, tid)
            self.assertEqual((t.technician.name, t.status), ("Other Tech", "assigned"))

    def test_10_auto_assign_picks_least_busy_technician(self):
        c = self.client_for("admin@helpdesk.com")
        with app.app_context():
            tid = Ticket.query.filter_by(title="Laptop screen cracked").first().id
        c.post(f"/tickets/{tid}/assign", data={"auto": "1"})
        with app.app_context():
            # Ali has no active tickets, Other Tech has one, so Ali wins
            self.assertEqual(db.session.get(Ticket, tid).technician_id, self.tech_id)

    # ---- cancel / reopen ----
    def test_11_requester_cancels_and_admin_reopens(self):
        c = self.client_for("bilal@test.com")
        c.post("/tickets/new", data={"title": "Duplicate request", "description": "x",
                                      "category": "account", "priority": "low"})
        with app.app_context():
            tid = Ticket.query.filter_by(title="Duplicate request").first().id
        c.post(f"/tickets/{tid}/status", data={"new_status": "cancelled", "notes": ""})
        self.assertEqual(self.ticket(tid).status, "open")               # reason is required
        c.post(f"/tickets/{tid}/status", data={"new_status": "cancelled", "notes": "Raised by mistake"})
        self.assertEqual(self.ticket(tid).status, "cancelled")
        a = self.client_for("admin@helpdesk.com")
        a.post(f"/tickets/{tid}/status", data={"new_status": "open", "notes": "Needed after all"})
        self.assertEqual(self.ticket(tid).status, "open")

    # ---- attachments ----
    def test_12_attachment_upload_and_access_control(self):
        c = self.client_for("bilal@test.com")
        c.post("/tickets/new", data={"title": "Has screenshot", "description": "see file",
                                      "category": "software", "priority": "low",
                                      "attachment": (io.BytesIO(b"hello log"), "error.log")},
               content_type="multipart/form-data")
        with app.app_context():
            att = Attachment.query.first()
            att_id, tid = att.id, att.ticket_id
        r = c.get(f"/attachments/{att_id}")
        self.assertEqual(r.data, b"hello log")
        r.close()
        # someone else cannot download it; a disallowed type is rejected
        self.assertEqual(self.client_for("maryam@test.com").get(f"/attachments/{att_id}").status_code, 403)
        c.post(f"/tickets/{tid}/note", data={"notes": "bad file", "attachment": (io.BytesIO(b"MZ"), "virus.exe")},
               content_type="multipart/form-data")
        with app.app_context():
            self.assertEqual(Attachment.query.count(), 1)

    # ---- accounts / security ----
    def test_13_wrong_password_rejected(self):
        c = app.test_client()
        r = c.post("/login", data={"email": "maryam@test.com", "password": "nope"})
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Wrong email or password", r.data)

    def test_14_login_lockout_after_repeated_failures(self):
        c = app.test_client()
        for _ in range(5):
            c.post("/login", data={"email": "lock@test.com", "password": "bad"})
        r = c.post("/login", data={"email": "lock@test.com", "password": "bad"})
        self.assertEqual(r.status_code, 429)
        FAILED_LOGINS.clear()

    def test_15_admin_deactivates_user(self):
        a = self.client_for("admin@helpdesk.com")
        with app.app_context():
            uid = make_user("Temp User", "temp@test.com", "requester")
        victim = self.client_for("temp@test.com")
        a.post(f"/admin/users/{uid}/active")
        self.assertEqual(victim.get("/tickets").status_code, 302)       # session no longer valid
        r = app.test_client().post("/login", data={"email": "temp@test.com", "password": "pass123"})
        self.assertIn(b"deactivated", r.data)

    def test_16_change_password(self):
        c = self.client_for("bilal@test.com")
        c.post("/profile/password", data={"old_password": "wrong", "new_password": "newpass1", "confirm_password": "newpass1"})
        self.assertEqual(app.test_client().post("/login", data={"email": "bilal@test.com", "password": "newpass1"}).status_code, 200)
        c.post("/profile/password", data={"old_password": "pass123", "new_password": "newpass1", "confirm_password": "newpass1"})
        self.assertEqual(app.test_client().post("/login", data={"email": "bilal@test.com", "password": "newpass1"}).status_code, 302)
        c.post("/profile/password", data={"old_password": "newpass1", "new_password": "pass123", "confirm_password": "pass123"})

    # ---- settings ----
    def test_17_sla_settings_change_overdue_logic(self):
        a = self.client_for("admin@helpdesk.com")
        data = {"org_name": "Campus IT", "allow_registration": "on",
                "sla_critical": "1", "sla_high": "2", "sla_medium": "3", "sla_low": "4"}
        self.assertEqual(a.post("/admin/settings", data=data).status_code, 302)
        self.assertIn(b"Campus IT", a.get("/").data)
        bad = dict(data, sla_low="0")
        a.post("/admin/settings", data=bad)
        self.assertIn(b'value="4"', a.get("/admin/settings").data)       # invalid value was not saved
        a.post("/admin/settings", data=dict(data, org_name="IT Help Desk", sla_critical="4",
                                            sla_high="8", sla_medium="24", sla_low="72"))

    def test_18_registration_can_be_switched_off(self):
        a = self.client_for("admin@helpdesk.com")
        base = {"org_name": "IT Help Desk", "sla_critical": "4", "sla_high": "8", "sla_medium": "24", "sla_low": "72"}
        a.post("/admin/settings", data=base)                             # checkbox missing = off
        self.assertEqual(app.test_client().get("/register").status_code, 302)
        a.post("/admin/settings", data=dict(base, allow_registration="on"))
        self.assertEqual(app.test_client().get("/register").status_code, 200)

    def test_19_every_page_renders_for_every_role(self):
        pages = ["/", "/tickets", "/tickets?overdue=1", "/tickets?sort=priority", "/tickets/new",
                 "/reports", "/admin/users", "/admin/settings", "/profile", "/notifications", "/health"]
        for email in ("admin@helpdesk.com", "ali@test.com", "maryam@test.com"):
            c = self.client_for(email)
            for p in pages:
                self.assertIn(c.get(p).status_code, (200, 403), f"{email} {p}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
