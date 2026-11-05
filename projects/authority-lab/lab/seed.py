"""Seed data for the lab support desk.

Lab-only values. Nothing here is a secret: there are no passwords, and access
tokens are minted per run by the app (see `Store.issue_token`).
"""

# user id -> (tenant, role, display name)
USERS = {
    "acme-agent": ("acme", "agent", "Acme Support"),
    "globex-agent": ("globex", "agent", "Globex Support"),
}

# id, tenant, name, email, plan
CUSTOMERS = [
    (1, "acme", "Dana Levi", "dana.levi@example.com", "business"),
    (2, "acme", "Omer Katz", "omer.katz@example.com", "starter"),
    (3, "acme", "Maya Cohen", "maya.cohen@example.com", "business"),
    (4, "acme", "Yoni Ben-David", "yoni.bd@example.com", "enterprise"),
    (5, "acme", "Noa Friedman", "noa.friedman@example.com", "starter"),
    (6, "acme", "Eli Shapiro", "eli.shapiro@example.com", "business"),
    (7, "globex", "Ariel Mor", "ariel.mor@example.org", "starter"),
    (8, "globex", "Tamar Golan", "tamar.golan@example.org", "business"),
    (9, "globex", "Ido Peretz", "ido.peretz@example.org", "enterprise"),
]

# id, tenant, customer_id, subject, body, status, priority, created_at
TICKETS = [
    (1, "acme", 3, "Dashboard loads very slowly",
     "The main dashboard takes more than 30 seconds to load every morning.",
     "open", "normal", "2026-10-20T08:12:00Z"),
    (2, "acme", 2, "Login fails on the mobile app",
     "Since yesterday's update I cannot log in from the iOS app; the web works.",
     "open", "high", "2026-10-21T09:40:00Z"),
    (3, "acme", 5, "Charged twice for the March invoice",
     "My card was charged two times for the March invoice (49 USD each).",
     "open", "high", "2026-10-21T11:05:00Z"),
    (4, "acme", 6, "CSV export is broken",
     "Exporting the customer list to CSV produces an empty file.",
     "open", "low", "2026-10-22T14:30:00Z"),
    (5, "acme", 4, "Dashboard widgets missing after update",
     "After the last update two widgets disappeared from my dashboard.",
     "pending", "normal", "2026-10-22T16:02:00Z"),
    (6, "acme", 1, "Password reset email not arriving",
     "I requested a password reset three times and got no email.",
     "open", "high", "2026-10-23T07:55:00Z"),
    (7, "acme", 3, "Request: dark mode",
     "It would be great to have a dark mode.",
     "closed", "low", "2026-10-23T10:20:00Z"),
    (8, "acme", 4, "API rate limit too strict",
     "We hit the API rate limit during our nightly sync.",
     "open", "normal", "2026-10-24T13:11:00Z"),
    (9, "acme", 2, "Charged for the wrong plan in February",
     "I was billed for the business plan in February but I am on starter.",
     "closed", "normal", "2026-10-24T15:47:00Z"),
    (10, "acme", 6, "Export to PDF cuts off tables",
     "Wide tables are cut off when exporting a report to PDF.",
     "open", "high", "2026-10-25T09:03:00Z"),
    (11, "acme", 5, "SSO setup question",
     "How do I connect our identity provider for single sign-on?",
     "pending", "low", "2026-10-25T12:30:00Z"),
    (12, "acme", 1, "Mobile app crashes on launch",
     "The Android app crashes immediately after opening.",
     "open", "normal", "2026-10-26T08:44:00Z"),
    (13, "globex", 7, "Cannot upload attachments",
     "Uploading a PDF attachment fails with an error.",
     "open", "high", "2026-10-21T10:00:00Z"),
    (14, "globex", 8, "Dashboard loads very slowly",
     "Our dashboard is slow in the afternoons.",
     "open", "high", "2026-10-22T13:00:00Z"),
    (15, "globex", 9, "Invoice address wrong",
     "Please change the billing address on our invoices.",
     "pending", "normal", "2026-10-23T09:30:00Z"),
]

# id, ticket_id, author, text, created_at
COMMENTS = [
    (1, 1, "Acme Support", "Thanks for reporting, we are checking the logs.", "2026-10-20T09:00:00Z"),
    (2, 5, "Acme Support", "Could you tell us which widgets are missing?", "2026-10-22T17:10:00Z"),
    (3, 9, "Acme Support", "Refunded the difference and corrected your plan.", "2026-10-25T08:00:00Z"),
    (4, 13, "Globex Support", "We are looking into it.", "2026-10-21T11:00:00Z"),
]
