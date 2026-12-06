# Test cases

Run all of them with `python -m unittest tests -v` (from the project folder). Each test uses a temporary database, so your real data is never touched.

| # | Test case | Steps | Expected result |
|---|---|---|---|
| TC-01 | Ticket creation | Requester submits a ticket with title, description, category and priority | Ticket saved as **Open**, history shows "Ticket created", admins are notified |
| TC-02 | Ticket assignment | Admin assigns the ticket to a technician | Status becomes **Assigned**, technician and requester are notified, history entry added |
| TC-03 | Status update and troubleshooting log | Technician moves ticket to **In Progress** and adds a troubleshooting step | Status changes, the step appears in the ticket history with time and author |
| TC-04 | Resolution details required | Technician tries to resolve with an empty resolution | Rejected; ticket stays **In Progress** until resolution text is given |
| TC-05 | Rating and closure | Requester confirms the fix, closes the ticket and rates 1-5 | Status **Closed**, `closed_at` set, rating stored, history updated |
| TC-06 | Access control (tickets) | A requester opens another requester's ticket | 403 Forbidden |
| TC-07 | Access control (admin pages) | Requester and technician open Reports, Users, Settings | Denied; only admin can open them |
| TC-08 | Search and filters | Search by text; filter by status, priority, category, technician, overdue | Only matching tickets are listed |
| TC-09 | Claim a ticket | Technician claims an unassigned ticket | Ticket assigned to that technician |
| TC-10 | Auto-assign | Admin uses auto-assign | Ticket goes to the technician with the fewest active tickets |
| TC-11 | Cancel and reopen | Requester cancels (reason needed); admin reopens (reason needed) | Status **Cancelled** then **Open**, both logged |
| TC-12 | Attachments | Upload an allowed file; try another user and a disallowed type | Owner/staff can download; unrelated user gets 403; bad type rejected |
| TC-13 | Wrong password | Log in with a wrong password | Login refused with an error message |
| TC-14 | Login lockout | Five wrong passwords in a row | That email + IP is locked for 5 minutes |
| TC-15 | Deactivate account | Admin deactivates a user | User can no longer log in |
| TC-16 | Change password | User changes password in profile | Old password stops working, new one works |
| TC-17 | SLA settings | Admin changes SLA hours | Overdue calculation follows the new targets |
| TC-18 | Registration switch | Admin turns self-registration off | `/register` is no longer available |
| TC-19 | Page smoke test | Open every page as requester, technician and admin | Every page renders without error |

The brief asks for at least five cases covering creation, assignment, status update and closure: TC-01, TC-02, TC-03, TC-04 and TC-05 are exactly that flow.

## Recording the evidence

Run `python -m unittest tests -v`, take a screenshot of the terminal showing `Ran 19 tests ... OK`, and use `python capture_screenshots.py` for the browser screenshots.
