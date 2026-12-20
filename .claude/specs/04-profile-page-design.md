# Spec Document

## 1. Overview

Design and implement a complete profile page for Spendly.

The page is the authenticated destination for successful login and gives users a clear view of their account, monthly spending, recent expenses, and logout action. It replaces the `/profile` placeholder route.

This specification depends on the database, registration, and login/logout workflows.

---

## 2. Depends on

- User authentication sessions:
  - `session["user_id"]`
  - `session["user_name"]`
- The existing `users` and `expenses` tables
- `get_db()` with `sqlite3.Row`
- Shared layout and visual tokens in `base.html` and `static/css/style.css`
- Login and logout routes

---

## 3. Route

### A. `GET /profile`

- Require an authenticated session
- Read `user_id` from `session`
- If no `user_id` exists, redirect to `/login`
- For authenticated users:
  - Render `profile.html`
  - Display the logged-in user's account and expense information

The profile route should remain in `app.py` and use `render_template()`, `redirect()`, `url_for()`, and `get_db()`.

---

## 4. Page Structure

Create `templates/profile.html` by extending `base.html`.

The page should use the existing Spendly visual language:

- Paper background
- Serif display headings
- DM Sans body text
- Dark green accent
- White cards
- Soft borders and restrained shadows
- Rupee currency formatting
- Responsive layouts

Use these blocks:

- `title`
- `content`
- `head` if page-specific CSS is needed
- `scripts` if page-specific behavior is needed

No JavaScript is required for the basic profile page.

---

## 5. Profile Header

The top of the page should contain:

- A compact welcome line
- The user's name as the main heading
- The user's email address
- A user avatar using the first letter of the name
- An account label such as `Personal account`
- A logout button or link

Example structure:

```text
PROFILE
Welcome back
[Avatar] [User Name]
         [email address]
         Personal account
                              Logout
```

Do not expose password or password hash values.

---

## 6. Summary Cards

Display a summary section with three cards:

### A. Monthly spending

- Total expenses for the current calendar month
- Prefix the value with `₹`
- Example label: `This month`

### B. All-time spending

- Total of all expenses belonging to the logged-in user
- Prefix the value with `₹`
- Example label: `Total spent`

### C. Expense count

- Number of expense records belonging to the logged-in user
- Example label: `Transactions`

When a user has no expenses:

- Display `₹0`
- Display `0` for the transaction count
- Do not show an error or crash

---

## 7. Recent Expenses

Display the user's most recent expenses in a card or table.

Use the existing expense schema:

- `amount`
- `category`
- `date`
- `description`

Requirements:

- Show up to five most recent records
- Order by expense date descending
- Use category labels
- Format amounts as rupees
- Display descriptions or `No description` when empty
- Format or leave dates in the existing `YYYY-MM-DD` form
- Do not include another user's expenses

Suggested table columns:

```text
Date | Description | Category | Amount
```

On small screens, the layout should remain readable through stacking or horizontal-safe overflow.

When no expenses exist, display a clear empty state:

- `No expenses yet`
- `Start tracking your spending to see it here`
- Optionally link to the add-expense route

The add-expense link may be included only if `/expenses/add` is implemented. The placeholder route must not be presented as working functionality.

---

## 8. Account Details

Include a small account details section:

- Name
- Email
- Account created date if available

For `created_at`, display the SQLite value in a readable form or a concise label; do not expose raw internal timestamps unnecessarily.

Keep password and password hash out of the page.

---

## 9. Navigation

The shared navbar should:

- Continue showing the user's name and Logout action while authenticated
- Show Sign in and Get started while unauthenticated
- Make the profile route easy to identify as the active authenticated area

This page does not require redesigning the entire navbar.

---

## 10. Database Queries

All expense and account queries must use `get_db()` and parameterized SQL.

Example summary queries:

```sql
SELECT COALESCE(SUM(amount), 0)
FROM expenses
WHERE user_id = ?
AND substr(date, 1, 7) = ?
```

```sql
SELECT COALESCE(SUM(amount), 0), COUNT(*)
FROM expenses
WHERE user_id = ?
```

```sql
SELECT date, category, description, amount
FROM expenses
WHERE user_id = ?
ORDER BY date DESC, id DESC
LIMIT 5
```

Use the user's session ID for every expense query.

Use `date.today().strftime("%Y-%m")` for the current month, or an equivalent clear implementation.

---

## 11. Files to Change

- `app.py`
  - Replace the `/profile` placeholder
  - Add authenticated-route behavior
  - Query account and expense data
  - Render `profile.html`
- `templates/base.html`
  - Retain existing authenticated and unauthenticated navbar behavior
  - Add or preserve the profile navigation link if appropriate
- `static/css/style.css`
  - Add profile-specific classes
  - Preserve existing responsive and design patterns

---

## 12. Files to Create

- `templates/profile.html`
- Optional focused tests such as `tests/test_profile.py`

No new database tables are required.

---

## 13. Test Cases

Add focused Flask tests where the repository test setup is available.

1. Unauthenticated `GET /profile` redirects to `/login`
2. Authenticated `GET /profile` returns status 200
3. Profile includes the logged-in user's name and email
4. Profile does not include another user's name or expenses
5. Monthly total includes only current-month expenses for the session user
6. All-time total and expense count are correct
7. Recent expenses are ordered newest first
8. The profile shows no more than five recent expenses
9. A user with no expenses sees zero totals and an empty state
10. Logout link is present and clears the session
11. Profile layout works visually at desktop and mobile widths

---

## 14. Definition of Done

- [ ] `/profile` requires authentication
- [ ] Unauthenticated users redirect to `/login`
- [ ] The route queries data with parameterized SQL
- [ ] The page uses `profile.html` with Jinja inheritance
- [ ] The logged-in user's name and email are displayed
- [ ] Monthly, all-time, and transaction totals are correct
- [ ] Recent expenses are limited to five and newest first
- [ ] No expense from another user is shown
- [ ] Empty expense state is handled clearly
- [ ] Rupee values use the `₹` symbol
- [ ] Password and password hash are never displayed
- [ ] Desktop and mobile layouts remain readable
- [ ] Existing logout behavior remains functional
