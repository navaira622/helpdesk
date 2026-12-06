"""Takes the report/presentation screenshots automatically.

1. Start the app in one terminal:   python app.py        (after:  python seed_demo.py)
2. In another terminal, once:       pip install playwright   and   playwright install chromium
3. Then run:                        python capture_screenshots.py
Images are saved in docs/screenshots/.
"""
import os
from playwright.sync_api import sync_playwright

BASE = os.environ.get("HELPDESK_URL", "http://127.0.0.1:5000")
OUT = os.path.join(os.path.dirname(__file__), "docs", "screenshots")
os.makedirs(OUT, exist_ok=True)

ROLES = {
    "requester": ("maryam@example.com", "user123"),
    "technician": ("ali@helpdesk.com", "tech123"),
    "admin": ("admin@helpdesk.com", "admin123"),
}
# (file name, path, role)
SHOTS = [
    ("01_login", "/login", None),
    ("02_requester_dashboard", "/", "requester"),
    ("03_new_ticket", "/tickets/new", "requester"),
    ("04_my_tickets_list", "/tickets", "requester"),
    ("05_technician_dashboard", "/", "technician"),
    ("06_ticket_detail_history", "/tickets/1", "technician"),
    ("07_tickets_search_filter", "/tickets?q=wifi&category=network", "admin"),
    ("08_admin_dashboard", "/", "admin"),
    ("09_reports", "/reports", "admin"),
    ("10_user_management", "/admin/users", "admin"),
    ("11_settings_sla", "/admin/settings", "admin"),
    ("12_notifications", "/notifications", "requester"),
]

def login(page, email, password):
    page.goto(BASE + "/login")
    page.fill("input[name=email]", email)
    page.fill("input[name=password]", password)
    page.click("button.btn-primary")
    page.wait_for_load_state("networkidle")

with sync_playwright() as p:
    browser = p.chromium.launch()
    for role in [None] + list(ROLES):
        ctx = browser.new_context(viewport={"width": 1366, "height": 850})
        page = ctx.new_page()
        if role:
            login(page, *ROLES[role])
        for name, path, r in SHOTS:
            if r != role:
                continue
            page.goto(BASE + path)
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(700)   # let charts animate
            page.screenshot(path=os.path.join(OUT, name + ".png"), full_page=True)
            print("saved", name)
        ctx.close()
    # mobile view
    ctx = browser.new_context(viewport={"width": 390, "height": 800}, device_scale_factor=2)
    page = ctx.new_page(); login(page, *ROLES["requester"])
    page.goto(BASE + "/"); page.wait_for_timeout(700)
    page.screenshot(path=os.path.join(OUT, "13_mobile_view.png"), full_page=True)
    print("saved 13_mobile_view")
    browser.close()
