const fs = require("fs");
const D = require("docx");
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, ImageRun, HeadingLevel, AlignmentType, WidthType, ShadingType, BorderStyle, LevelFormat, PageBreak, TableOfContents, Footer, PageNumber } = D;

const NAVY = "0F2A47", BLUE = "2563EB", GREY = "F1F5F9";
const W = 9026; // A4 with 1" margins
const img = (f) => fs.readFileSync("diagrams/" + f);
const p = (t, o = {}) => new Paragraph({ spacing: { after: 120, line: 300 }, ...o, children: [].concat(t).map(x => typeof x === "string" ? new TextRun(x) : x) });
const b = (t) => new TextRun({ text: t, bold: true });
const h1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(t)] });
const h2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] });
const bullet = (t) => new Paragraph({ numbering: { reference: "bul", level: 0 }, spacing: { after: 60 }, children: [].concat(t).map(x => typeof x === "string" ? new TextRun(x) : x) });
const num = (t, ref = "num") => new Paragraph({ numbering: { reference: ref, level: 0 }, spacing: { after: 60 }, children: [new TextRun(t)] });
const pb = () => new Paragraph({ children: [new PageBreak()] });
const border = { style: BorderStyle.SINGLE, size: 4, color: "CBD5E1" };
const borders = { top: border, bottom: border, left: border, right: border };
function table(widths, header, rows) {
  const cell = (t, w, hd) => new TableCell({ width: { size: w, type: WidthType.DXA }, borders,
    shading: hd ? { fill: NAVY, type: ShadingType.CLEAR, color: "auto" } : undefined,
    margins: { top: 70, bottom: 70, left: 110, right: 110 },
    children: [new Paragraph({ children: [new TextRun({ text: t, bold: hd, color: hd ? "FFFFFF" : "1E293B", size: 20 })] })] });
  return new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: widths,
    rows: [new TableRow({ tableHeader: true, children: header.map((t, i) => cell(t, widths[i], true)) }),
      ...rows.map(r => new TableRow({ cantSplit: true, children: r.map((t, i) => cell(t, widths[i], false)) }))] });
}
function figure(file, wpx, hpx, caption) {
  return [new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 60 }, children: [new ImageRun({ type: "png", data: img(file), transformation: { width: wpx, height: hpx } })] }),
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 }, children: [new TextRun({ text: caption, italics: true, size: 20, color: "475569" })] })];
}
function shot(n, title) {
  return [new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: [W], rows: [new TableRow({ height: { value: 3400, rule: "atLeast" }, children: [new TableCell({ width: { size: W, type: WidthType.DXA }, borders, shading: { fill: GREY, type: ShadingType.CLEAR, color: "auto" }, verticalAlign: "center",
    children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: `Paste screenshot: docs/screenshots/${n}.png`, color: "64748B", size: 20 })] })] })] })] }),
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 60, after: 240 }, children: [new TextRun({ text: title, italics: true, size: 20, color: "475569" })] })];
}

const cover = [
  new Paragraph({ spacing: { before: 2200, after: 200 }, alignment: AlignmentType.CENTER, children: [new TextRun({ text: "PROJECT REPORT", size: 26, bold: true, color: BLUE, characterSpacing: 80 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 }, children: [new TextRun({ text: "IT Help Desk and Ticket Management System", size: 56, bold: true, color: NAVY })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 1400 }, border: { bottom: { style: BorderStyle.SINGLE, size: 12, color: BLUE, space: 12 } }, children: [new TextRun({ text: "A centralized system for recording, assigning, tracking and resolving technical support requests", size: 24, color: "475569" })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 160 }, children: [new TextRun({ text: "GROUP NO 16", size: 28, bold: true, color: NAVY })] }),
  ...["Fatima Rauf", "Navaira Hamid", "Noor e Sehar"].map(n => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 60 }, children: [new TextRun({ text: n, size: 26 })] })),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 1200 }, children: [new TextRun({ text: "Built with Python (Flask), SQLite, Bootstrap 5 and Chart.js", size: 22, color: "64748B" })] }),
  pb(),
];

const body = [
  new Paragraph({ children: [new TextRun({ text: "Table of Contents", bold: true, size: 32, color: NAVY })], spacing: { after: 200 } }),
  new TableOfContents("Contents", { hyperlink: true, headingStyleRange: "1-2" }),
  pb(),

  h1("1. Introduction"),
  p("Every organization that depends on computers needs a dependable way to deal with technical problems. When requests arrive by phone, chat or in the corridor, they are forgotten, nobody knows who is working on what, and there is no record of how a problem was fixed. This project is a web-based IT help desk that replaces that with one central system."),
  p("Users submit tickets for network, hardware, software and account problems. Technicians pick them up, record every troubleshooting step and write the resolution. Administrators assign work, watch performance against service targets and read reports."),
  h2("1.1 Objectives"),
  bullet("Provide one place to record, assign, track and resolve support requests."),
  bullet("Support three roles (requester, technician, administrator) with different permissions."),
  bullet("Keep a complete, timestamped history of every ticket, including troubleshooting actions and resolution details."),
  bullet("Offer search, filtering and a reporting dashboard with SLA monitoring."),
  bullet("Be easy to install and demonstrate: one Python command, no internet needed after setup."),
  h2("1.2 Scope"),
  p("The system covers the full life of a ticket from submission to closure, user and role administration, notifications, attachments, reporting and CSV export. It is designed for a campus or small office network and runs on any computer with Python."),

  h1("2. Requirements"),
  h2("2.1 Functional requirements"),
  table([700, 8326], ["ID", "Requirement"], [
    ["F1", "Users can register and log in; each user has one role."],
    ["F2", "Requesters can create tickets with title, description, category, priority and an optional attachment."],
    ["F3", "Requesters can track the status of their own tickets, comment, cancel, confirm a fix or reopen, and rate the service."],
    ["F4", "Technicians can see their tickets and the unassigned queue, claim tickets, change status and priority of their own tickets, log troubleshooting steps and record the resolution."],
    ["F5", "Administrators can assign or reassign tickets (manually or automatically), change priority, manage users and edit settings."],
    ["F6", "Tickets are classified as network, hardware, software or account, with priorities low, medium, high and critical."],
    ["F7", "Every action on a ticket is stored in a history timeline."],
    ["F8", "Users can search and filter tickets and sort the list."],
    ["F9", "A dashboard and reports page show workload, trends, SLA performance and technician statistics, with CSV export."],
  ]),
  p(""),
  h2("2.2 Non-functional requirements"),
  bullet([b("Security: "), "hashed passwords, CSRF protection, login lockout, server-side role checks."]),
  bullet([b("Usability: "), "responsive Bootstrap layout, light and dark themes, clear status colours."]),
  bullet([b("Portability: "), "SQLite database, all front-end libraries bundled, optional Docker deployment."]),
  bullet([b("Maintainability: "), "single-file Flask application with automated tests."]),

  h1("3. System Architecture"),
  p("The system follows a three-tier architecture. The browser renders Jinja2 templates styled with Bootstrap and draws charts with Chart.js. The Flask application holds all business rules: authentication, role-based access control, the ticket workflow, assignment, SLA logic, notifications and reports. Data is stored in SQLite through the SQLAlchemy ORM, and uploaded files are kept in a protected folder that is only served to people allowed to see the ticket."),
  ...figure("architecture.png", 600, 305, "Figure 1: System architecture"),
  h2("3.1 Technology stack"),
  table([2300, 6726], ["Layer", "Technology and purpose"], [
    ["Backend", "Python 3 with Flask; Flask-Login for sessions; Flask-SQLAlchemy as ORM"],
    ["Database", "SQLite (file based, zero configuration); the ORM allows PostgreSQL or MySQL through one setting"],
    ["Front end", "HTML5, CSS3, JavaScript, Bootstrap 5, Bootstrap Icons, Chart.js (all bundled offline)"],
    ["Testing", "Python unittest with Flask test client (19 test cases)"],
    ["Deployment", "python app.py, or Docker with gunicorn (Dockerfile and docker-compose.yml included)"],
    ["Version control", "Git"],
  ]),
  p(""),
  h2("3.2 Request flow"),
  num("The user opens a page; Flask-Login checks the session and the role."),
  num("The route validates the form and the CSRF token, then applies the business rules (for example, only valid status transitions)."),
  num("The change is saved through the ORM and a line is added to the ticket history."),
  num("Notifications are created for the people affected."),
  num("The page is rendered from a Jinja2 template and returned to the browser."),

  h1("4. Database Design"),
  p("The database has six tables. The ticket table is at the centre: it links to the requester and the assigned technician in the user table, and owns its history entries and attachments. Notifications point to a user and optionally a ticket. Settings hold SLA targets and system options."),
  ...figure("er_diagram.png", 600, 351, "Figure 2: Entity-relationship diagram"),
  h2("4.1 Table descriptions"),
  table([2000, 7026], ["Table", "Purpose and key columns"], [
    ["user", "Accounts. name, email (unique), password_hash, role (requester / technician / admin), active, created_at, last_login."],
    ["ticket", "The support request. title, description, category, priority, status, requester_id, technician_id, created_at, updated_at, resolved_at, closed_at, resolution, rating, feedback."],
    ["ticket_history", "Audit trail. ticket_id, user_id, action, notes (troubleshooting detail or resolution), timestamp."],
    ["attachment", "Uploaded files. ticket_id, user_id, original filename, stored_name, size, uploaded_at."],
    ["notification", "In-app alerts. user_id, ticket_id, message, is_read, created_at."],
    ["setting", "Key/value options: SLA hours per priority, organisation name, registration on/off."],
  ]),
  p(""),
  p("The complete SQL is in docs/schema.sql. The application creates the tables automatically on first start and upgrades older databases."),

  h1("5. User Roles and Permissions"),
  table([3300, 1900, 1900, 1926], ["Action", "Requester", "Technician", "Administrator"], [
    ["Create tickets", "Yes", "No", "Yes"],
    ["View tickets", "Own only", "Own + unassigned", "All"],
    ["Comment / add attachments", "Own tickets", "Visible tickets", "All"],
    ["Claim an unassigned ticket", "No", "Yes", "Yes"],
    ["Assign / reassign / auto-assign", "No", "No", "Yes"],
    ["Change priority", "No", "Own tickets", "Yes"],
    ["Update status, log troubleshooting", "Cancel / confirm / reopen own", "Yes (assigned)", "Yes"],
    ["Resolve with resolution details", "No", "Yes", "Yes"],
    ["Close a ticket", "Yes (own, after resolve)", "No", "Yes"],
    ["Rate the service (1-5)", "Yes (own)", "No", "No"],
    ["Reports and CSV export", "No", "No", "Yes"],
    ["Manage users and settings", "No", "No", "Yes"],
  ]),
  p(""),
  p("These rules are enforced on the server for every request, not only hidden in the menus. Test cases TC-06 and TC-07 prove it."),

  h1("6. Features"),
  h2("6.1 Categories and priorities"),
  table([2200, 6826], ["Category", "Typical problems"], [
    ["Network", "Wi-Fi or LAN not connecting, VPN drops, slow internet, switch or router faults"],
    ["Hardware", "Keyboard, monitor, printer, projector, PC will not start"],
    ["Software", "Installation, licence, application errors, email client problems"],
    ["Account", "Locked account, password reset, shared-drive or portal access"],
  ]),
  p(""),
  table([2200, 2600, 4226], ["Priority", "Default SLA target", "Meaning"], [
    ["Critical", "4 hours", "Many users affected or work completely stopped"],
    ["High", "8 hours", "Important service degraded"],
    ["Medium", "24 hours", "Single user, workaround available"],
    ["Low", "72 hours", "Minor or planned request"],
  ]),
  p(""),
  p("SLA targets can be changed under Settings; tickets past their target are flagged as overdue everywhere in the system."),
  h2("6.2 Ticket life cycle"),
  ...figure("lifecycle.png", 600, 203, "Figure 3: Ticket status life cycle"),
  p("Only the transitions in the diagram are allowed. Resolving requires resolution details, and cancelling or reopening requires a reason, so the history always explains what happened."),
  h2("6.3 Ticket history"),
  p("Each ticket page shows a timeline of everything that happened: creation, assignment, status changes, troubleshooting steps, comments, attachments, resolution details and the user rating. Each entry shows who did it and when (times are shown in Pakistan time)."),
  h2("6.4 Search, filtering and sorting"),
  p("The ticket list supports free-text search and filters for status, priority, category, technician and overdue tickets, with sorting and pagination. Requesters only ever see their own tickets in the results."),
  h2("6.5 Dashboard and reports"),
  bullet("Dashboard cards for total, active, overdue, resolved/closed and unassigned tickets, status/priority/category charts and recent activity."),
  bullet("Reports with charts for tickets by category, priority and status, tickets per period, SLA compliance, average resolution time, technician workload and customer ratings."),
  bullet("CSV export of the report data for spreadsheets."),
  h2("6.6 Additional features"),
  bullet("In-app notifications with unread counter."),
  bullet("File attachments (screenshots and logs) restricted by type and size."),
  bullet("Profile page with password change; light and dark themes; responsive layout for phones."),
  bullet("Admin user management: create users, change role, reset password, deactivate."),

  h1("7. Security"),
  bullet("Passwords are stored as salted hashes, never in plain text."),
  bullet("Every form carries a CSRF token."),
  bullet("Five wrong passwords lock that email and IP for five minutes."),
  bullet("Role checks run on the server; attachments are served only to authorised users."),
  bullet("Uploads are limited by file type and size."),
  p("The development server uses plain HTTP, so on a shared network passwords can be read by a packet sniffer such as Wireshark. A production deployment should sit behind HTTPS (for example nginx with a certificate)."),

  h1("8. Testing"),
  p("Nineteen automated test cases run with python -m unittest tests -v. They use a temporary database. The brief's required flow (creation, assignment, status update, closure) is covered by TC-01 to TC-05."),
  table([800, 2900, 5326], ["#", "Test case", "Expected result"], [
    ["TC-01", "Ticket creation", "Ticket saved as Open; history entry; admins notified"],
    ["TC-02", "Ticket assignment", "Status Assigned; technician and requester notified"],
    ["TC-03", "Status update + troubleshooting log", "In Progress; step stored in the history"],
    ["TC-04", "Resolution details required", "Empty resolution rejected; accepted with text"],
    ["TC-05", "Rating and closure", "Closed with timestamp; rating stored"],
    ["TC-06", "Other user's ticket", "403 Forbidden"],
    ["TC-07", "Admin-only pages", "Denied to requester and technician"],
    ["TC-08", "Search and filters", "Only matching tickets listed"],
    ["TC-09", "Technician claims ticket", "Ticket assigned to that technician"],
    ["TC-10", "Auto-assign", "Least busy technician is chosen"],
    ["TC-11", "Cancel and reopen", "Reason required; both steps logged"],
    ["TC-12", "Attachments", "Authorised access only; bad types rejected"],
    ["TC-13", "Wrong password", "Login refused"],
    ["TC-14", "Login lockout", "Locked after repeated failures"],
    ["TC-15", "Deactivate user", "User can no longer log in"],
    ["TC-16", "Change password", "Old password stops working"],
    ["TC-17", "SLA settings", "Overdue logic follows new targets"],
    ["TC-18", "Registration switch", "Registration disabled when off"],
    ["TC-19", "Page smoke test", "Every page renders for every role"],
  ]),
  p(""),
  p("Full step-by-step descriptions are in docs/TEST_CASES.md."),

  h1("9. Setup Instructions"),
  h2("9.1 Windows (PowerShell)"),
  num("Install Python 3.10 or newer.", "num2"),
  num("Open the project folder and create a virtual environment: python -m venv venv", "num2"),
  num("Activate it: venv\\Scripts\\activate", "num2"),
  num("Install the packages: pip install -r requirements.txt", "num2"),
  num("Optional demo data: python seed_demo.py", "num2"),
  num("Start the server: python app.py and open http://127.0.0.1:5000", "num2"),
  p("Other computers on the same network can open http://<your-PC-IP>:5000."),
  h2("9.2 Docker (optional)"),
  p("Run docker compose up --build and open http://localhost:5000. Data is kept in a Docker volume."),
  h2("9.3 Demo accounts"),
  table([2300, 3800, 2926], ["Role", "Email", "Password"], [
    ["Administrator", "admin@helpdesk.com", "admin123"],
    ["Technician", "ali@helpdesk.com, sara@helpdesk.com", "tech123"],
    ["Requester", "maryam@example.com, bilal@example.com, hamza@example.com", "user123"],
  ]),
  p(""),
  p("These are demo passwords; change them before any real use."),

  h1("10. Limitations and Future Work"),
  bullet("E-mail and SMS notifications (currently in-app only)."),
  bullet("Knowledge base of common solutions and automatic suggestions."),
  bullet("Pause-the-clock SLA rules and business-hours calendars."),
  bullet("PostgreSQL for larger deployments and HTTPS by default."),
  bullet("REST API and integration with Active Directory / LDAP login."),

  h1("11. Conclusion"),
  p("The project delivers a complete help desk: users can report problems in a few clicks, technicians have a clear queue and a place to document every step, and administrators can see workload and SLA performance at a glance. The strict ticket life cycle and the history timeline make every case traceable, and the automated tests show that the main workflows behave as designed."),
  pb(),

  h1("Appendix A: Screenshots"),
  p("Run python capture_screenshots.py (see the script header) to create these images automatically, then insert them below."),
  ...[["01_login", "Login page"], ["02_requester_dashboard", "Requester dashboard"], ["03_new_ticket", "Ticket creation form"], ["04_my_tickets_list", "Ticket list for a requester"],
    ["05_technician_dashboard", "Technician dashboard and queue"], ["06_ticket_detail_history", "Ticket detail with troubleshooting history"], ["07_tickets_search_filter", "Search and filtering"],
    ["08_admin_dashboard", "Administrator dashboard"], ["09_reports", "Reports with charts"], ["10_user_management", "User management"], ["11_settings_sla", "SLA settings"], ["12_notifications", "Notifications"], ["13_mobile_view", "Responsive mobile view"]].flatMap(([n, t], i) => shot(n, `Figure A${i + 1}: ${t}`)),
];

const doc = new Document({
  features: { updateFields: true },
  creator: "Group 16", title: "IT Help Desk and Ticket Management System - Report",
  styles: {
    default: { document: { run: { font: "Calibri", size: 22 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: "Calibri", size: 34, bold: true, color: NAVY }, paragraph: { spacing: { before: 360, after: 160 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: "Calibri", size: 26, bold: true, color: BLUE }, paragraph: { spacing: { before: 240, after: 100 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [
    { reference: "bul", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] },
    { reference: "num2", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 360 } } } }] },
    { reference: "num", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 360 } } } }] },
  ] },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1440, bottom: 1300, left: 1440, right: 1440 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "IT Help Desk and Ticket Management System  |  Page ", size: 18, color: "64748B" }), new TextRun({ children: [PageNumber.CURRENT], size: 18, color: "64748B" })] })] }) },
    children: [...cover, ...body],
  }],
});
Packer.toBuffer(doc).then(buf => { fs.writeFileSync("/home/claude/helpdesk/docs/Project_Report.docx", buf); console.log("report written"); });
