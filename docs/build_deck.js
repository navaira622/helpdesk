const pptxgen = require("pptxgenjs");
const { applyTheme } = require("/mnt/skills/public/pptx/scripts/apply_theme.js");
const THEME = { name: "HelpDesk", headFontFace: "Calibri", bodyFontFace: "Calibri",
  colors: { dk1: "1E293B", lt1: "FFFFFF", dk2: "0F2A47", lt2: "F1F5F9", accent1: "2563EB", accent2: "0D9488", accent3: "F59E0B", accent4: "7C3AED", accent5: "B91C1C", accent6: "64748B", hlink: "2563EB", folHlink: "7C3AED" } };
const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625
pres.title = "IT Help Desk and Ticket Management System";
pres.author = "Group 16";
pres.theme = { headFontFace: "Calibri", bodyFontFace: "Calibri" };
const C = pres.SchemeColor;

pres.defineSlideMaster({ title: "DARK", background: { color: "0F2A47" } });
pres.defineSlideMaster({ title: "CONTENT", background: { color: "FFFFFF" },
  objects: [{ rect: { x: 0, y: 0, w: 10, h: 0.95, fill: { color: "F1F5F9" } } }],
  slideNumber: { x: 9.3, y: 5.25, w: 0.5, h: 0.25, fontSize: 10, color: "64748B" },
  slideNumberTitle: false });

const IMG = (f) => "diagrams/" + f;
function title(s, text, sub) {
  s.addText(text, { x: 0.5, y: 0.15, w: 9, h: 0.65, fontSize: 28, bold: true, color: "0F2A47", isTextBox: true, margin: 0, valign: "middle" });
}
function card(s, x, y, w, h, head, body, color, fs = 13) {
  s.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: "FFFFFF" }, line: { color: "E2E8F0", width: 1 }, shadow: { type: "outer", color: "000000", blur: 6, offset: 2, angle: 90, opacity: 0.12 } });
  s.addShape(pres.shapes.RECTANGLE, { x, y, w: 0.09, h, fill: { color }, line: { color } });
  s.addText(head, { x: x + 0.25, y: y + 0.1, w: w - 0.4, h: 0.4, fontSize: 15, bold: true, color: "0F2A47", isTextBox: true, margin: 0 });
  s.addText(body, { x: x + 0.25, y: y + 0.5, w: w - 0.4, h: h - 0.6, fontSize: fs, color: "334155", isTextBox: true, margin: 0, valign: "top" });
}

// 1 Title
let s = pres.addSlide({ masterName: "DARK" });
s.addShape(pres.shapes.OVAL, { x: 7.2, y: -1.2, w: 4.6, h: 4.6, fill: { color: "2563EB", transparency: 70 }, line: { color: "2563EB", transparency: 100 } });
s.addShape(pres.shapes.OVAL, { x: 8.2, y: 3.3, w: 3.2, h: 3.2, fill: { color: "0D9488", transparency: 65 }, line: { color: "0D9488", transparency: 100 } });
s.addText("IT HELP DESK PROJECT", { x: 0.7, y: 1.1, w: 7, h: 0.4, fontSize: 14, bold: true, color: "5EEAD4", charSpacing: 4, isTextBox: true, margin: 0 });
s.addText("IT Help Desk and Ticket Management System", { x: 0.7, y: 1.55, w: 7.4, h: 1.5, fontSize: 40, bold: true, color: "FFFFFF", isTextBox: true, margin: 0, valign: "top" });
s.addText("Record, assign, track and resolve technical support requests in one place", { x: 0.7, y: 3.1, w: 7, h: 0.6, fontSize: 16, color: "CBD5E1", isTextBox: true, margin: 0 });
s.addText([{ text: "Group 16", options: { bold: true, breakLine: true } }, { text: "Fatima Rauf  |  Navaira Hamid  |  Noor e Sehar" }], { x: 0.7, y: 4.2, w: 8, h: 0.7, fontSize: 14, color: "FFFFFF", isTextBox: true, margin: 0 });
s.addNotes("Introduce the group and the project in one sentence.");

// 2 Problem & objectives
s = pres.addSlide({ masterName: "CONTENT" }); title(s, "The problem and our goal");
card(s, 0.5, 1.3, 4.3, 3.6, "Without a help desk", "Requests arrive by phone, chat or in the corridor.\n\nNobody knows who is working on what.\n\nThere is no record of how a problem was fixed.\n\nManagement cannot measure response times.", "B91C1C", 17);
card(s, 5.2, 1.3, 4.3, 3.6, "With our system", "One central place for every request.\n\nClear owner, priority and status for each ticket.\n\nFull history of troubleshooting steps and resolution.\n\nDashboard, SLA tracking and reports.", "0D9488", 17);
s.addNotes("Explain why a ticket system matters.");

// 3 Architecture
s = pres.addSlide({ masterName: "CONTENT" }); title(s, "System architecture");
s.addImage({ path: IMG("architecture.png"), x: 1.05, y: 1.1, w: 7.9, h: 4.06 });
s.addNotes("Three tiers: browser, Flask application, SQLite database.");

// 4 Tech stack
s = pres.addSlide({ masterName: "CONTENT" }); title(s, "Technology stack");
[["Backend", "Python 3 + Flask\nFlask-Login, SQLAlchemy ORM", "2563EB"], ["Database", "SQLite (file based)\n6 related tables", "0D9488"], ["Front end", "HTML, CSS, JavaScript\nBootstrap 5, Chart.js", "7C3AED"],
 ["Quality", "19 automated test cases\nunittest + Flask test client", "F59E0B"], ["Deployment", "python app.py\nor Docker + gunicorn", "B91C1C"], ["Teamwork", "Git version control\nREADME + setup guide", "64748B"]]
 .forEach(([h, b, c], i) => card(s, 0.5 + (i % 3) * 3.1, 1.3 + Math.floor(i / 3) * 1.9, 2.9, 1.7, h, b, c));

// 5 DB
s = pres.addSlide({ masterName: "CONTENT" }); title(s, "Database design");
s.addImage({ path: IMG("er_diagram.png"), x: 1.58, y: 1.05, w: 6.83, h: 4.15 });
s.addNotes("ticket is the centre; users link as requester and technician. History records every action.");

// 6 Roles
s = pres.addSlide({ masterName: "CONTENT" }); title(s, "Three user roles");
card(s, 0.5, 1.3, 2.9, 3.6, "Requester", "Submit tickets\nTrack status\nComment and attach files\nCancel, confirm fix or reopen\nRate the service 1-5", "0D9488", 16);
card(s, 3.55, 1.3, 2.9, 3.6, "Technician", "See own + unassigned queue\nClaim tickets\nUpdate status + priority\nLog troubleshooting steps\nWrite resolution details", "2563EB", 16);
card(s, 6.6, 1.3, 2.9, 3.6, "Administrator", "Assign / auto-assign\nChange priority\nManage users and roles\nEdit SLA settings\nReports and CSV export", "0F2A47", 16);

// 7 Lifecycle
s = pres.addSlide({ masterName: "CONTENT" }); title(s, "Ticket life cycle");
s.addImage({ path: IMG("lifecycle.png"), x: 0.5, y: 1.15, w: 9, h: 3.1 });
s.addText("Resolving needs resolution details. Cancelling and reopening need a reason. Every step is saved in the ticket history.", { x: 0.5, y: 4.45, w: 9, h: 0.6, fontSize: 14, color: "334155", isTextBox: true, margin: 0, align: "center" });

// 8 Features
s = pres.addSlide({ masterName: "CONTENT" }); title(s, "Key features");
[["Categories", "Network, hardware, software, account", "2563EB"], ["Priorities + SLA", "Low, medium, high, critical with due times", "F59E0B"], ["Ticket history", "Timeline of every action and note", "0D9488"],
 ["Search + filters", "Text, status, priority, category, technician, overdue", "7C3AED"], ["Notifications", "In-app alerts for assignment and updates", "B91C1C"], ["Attachments", "Screenshots and logs, access controlled", "64748B"]]
 .forEach(([h, b, c], i) => card(s, 0.5 + (i % 3) * 3.1, 1.3 + Math.floor(i / 3) * 1.9, 2.9, 1.7, h, b, c));

// 9 Dashboard & SLA
s = pres.addSlide({ masterName: "CONTENT" }); title(s, "Dashboard, reports and SLA targets");
[["4 h", "Critical"], ["8 h", "High"], ["24 h", "Medium"], ["72 h", "Low"]].forEach(([v, l], i) => {
  const x = 0.5 + i * 2.3;
  s.addShape(pres.shapes.RECTANGLE, { x, y: 1.25, w: 2.1, h: 1.3, fill: { color: ["B91C1C", "F59E0B", "2563EB", "0D9488"][i] }, line: { color: "FFFFFF", transparency: 100 } });
  s.addText(v, { x, y: 1.3, w: 2.1, h: 0.8, fontSize: 36, bold: true, color: "FFFFFF", align: "center", isTextBox: true, margin: 0 });
  s.addText(l, { x, y: 2.05, w: 2.1, h: 0.4, fontSize: 14, color: "FFFFFF", align: "center", isTextBox: true, margin: 0 });
});
s.addText("Default targets, editable by the administrator", { x: 0.5, y: 2.6, w: 9, h: 0.3, fontSize: 11, italic: true, color: "64748B", isTextBox: true, margin: 0 });
s.addText([
  { text: "Charts by status, category, priority and day", options: { bullet: true, breakLine: true } },
  { text: "Average resolution time and % within SLA", options: { bullet: true, breakLine: true } },
  { text: "Technician workload, resolved count and ratings", options: { bullet: true, breakLine: true } },
  { text: "Overdue ticket list and CSV export", options: { bullet: true } }],
  { x: 0.5, y: 3.1, w: 9, h: 1.8, fontSize: 16, color: "1E293B", paraSpaceAfter: 8, isTextBox: true, margin: 0, valign: "top" });

// 10 Test cases
s = pres.addSlide({ masterName: "CONTENT" }); title(s, "Demonstration: core test cases");
const hd = (t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: "0F2A47" } } });
s.addTable([[hd("#"), hd("Test case"), hd("Expected result")],
 ["TC-01", "Ticket creation", "Saved as Open, history entry, admins notified"],
 ["TC-02", "Assignment", "Status Assigned, technician notified"],
 ["TC-03", "Status update + troubleshooting", "In Progress, step stored in history"],
 ["TC-04", "Resolution details", "Empty resolution rejected, accepted with text"],
 ["TC-05", "Rating and closure", "Closed with timestamp, rating saved"],
 ["TC-06", "Access control", "Other users' tickets give 403"]],
 { x: 0.5, y: 1.2, w: 9, colW: [1, 3.2, 4.8], fontSize: 13, color: "1E293B", border: { type: "solid", pt: 0.5, color: "CBD5E1" }, rowH: 0.5, valign: "middle" });
s.addText("Run: python -m unittest tests -v", { x: 0.5, y: 4.9, w: 9, h: 0.3, fontSize: 12, color: "64748B", fontFace: "Consolas", isTextBox: true, margin: 0 });

// 11 Testing summary
s = pres.addSlide({ masterName: "CONTENT" }); title(s, "Testing coverage");
s.addText("19", { x: 0.5, y: 1.3, w: 3, h: 1.6, fontSize: 96, bold: true, color: "2563EB", isTextBox: true, margin: 0, valign: "middle" });
s.addText("automated test cases", { x: 0.5, y: 2.9, w: 3.2, h: 0.4, fontSize: 16, color: "334155", isTextBox: true, margin: 0 });
s.addText([
  { text: "Full ticket workflow: create, assign, update, resolve, close", options: { bullet: true, breakLine: true } },
  { text: "Role-based access control and ticket privacy", options: { bullet: true, breakLine: true } },
  { text: "Search, filters, claiming and auto-assignment", options: { bullet: true, breakLine: true } },
  { text: "Cancel, reopen and attachments", options: { bullet: true, breakLine: true } },
  { text: "Login lockout, password change, account deactivation", options: { bullet: true, breakLine: true } },
  { text: "Every page for every role", options: { bullet: true } }],
  { x: 4.2, y: 1.3, w: 5.3, h: 3.4, fontSize: 15, color: "1E293B", paraSpaceAfter: 8, isTextBox: true, margin: 0, valign: "top" });

// 12 Demo script
s = pres.addSlide({ masterName: "CONTENT" }); title(s, "Live demo flow");
["Requester logs in and submits a network ticket", "Admin sees the new ticket and assigns a technician", "Technician starts work and logs troubleshooting steps", "Technician resolves with resolution details", "Requester confirms, closes and rates the service", "Admin opens Reports to see SLA and workload"].forEach((t, i) => {
  const y = 1.2 + i * 0.62;
  s.addShape(pres.shapes.OVAL, { x: 0.6, y, w: 0.46, h: 0.46, fill: { color: "2563EB" }, line: { color: "2563EB" } });
  s.addText(String(i + 1), { x: 0.6, y, w: 0.46, h: 0.46, fontSize: 14, bold: true, color: "FFFFFF", align: "center", valign: "middle", isTextBox: true, margin: 0 });
  s.addText(t, { x: 1.3, y, w: 8, h: 0.46, fontSize: 16, color: "1E293B", valign: "middle", isTextBox: true, margin: 0 });
});

// 13 Conclusion
s = pres.addSlide({ masterName: "DARK" });
s.addText("Conclusion and future work", { x: 0.7, y: 0.6, w: 8.6, h: 0.8, fontSize: 32, bold: true, color: "FFFFFF", isTextBox: true, margin: 0 });
s.addText([{ text: "A complete help desk with roles, workflow, history, search and reporting", options: { bullet: true, breakLine: true } },
  { text: "Easy to install: one Python command, works offline on a LAN", options: { bullet: true, breakLine: true } },
  { text: "Next: e-mail alerts, knowledge base, LDAP login, HTTPS and PostgreSQL", options: { bullet: true } }],
  { x: 0.7, y: 1.7, w: 8.6, h: 2.2, fontSize: 18, color: "E2E8F0", paraSpaceAfter: 12, isTextBox: true, margin: 0, valign: "top" });
s.addText("Thank you  |  Questions?", { x: 0.7, y: 4.3, w: 8.6, h: 0.6, fontSize: 24, bold: true, color: "5EEAD4", isTextBox: true, margin: 0 });

(async () => {
  await pres.writeFile({ fileName: "Project_Presentation.pptx" });
  await applyTheme("Project_Presentation.pptx", THEME);
  console.log("deck written");
})();
