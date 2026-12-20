# Profile Page Implementation Plan

## 1. Scope

Implement the authenticated `/profile` page according to `.claude/specs/04-profile-page-design.md`.

Read and preserve the repository conventions in `.github/copilot-instructions.md`:

- Use Flask route functions in `app.py`
- Use Jinja inheritance from `base.html`
- Use `get_db()` for database access
- Use parameterized SQL
- Preserve the Spendly rupee and personal-finance visual language
- Keep profile and expense behavior isolated from unrelated routes

No database schema migration is required.

---

## 2. Route Implementation

Update `app.py`:

1. Replace the `/profile` placeholder.
2. Read `session["user_id"]`.
3. Redirect unauthenticated users to `url_for("login")`.
4. Use `get_db()` to fetch the authenticated user:

```sql
SELECT id, name, email, created_at
FROM users
WHERE id = ?
```

5. If no user row exists, clear the stale session and redirect to login.
6. Calculate the current-month key using `date.today().strftime("%Y-%m")`.
7. Query monthly spending:

```sql
SELECT COALESCE(SUM(amount), 0)
FROM expenses
WHERE user_id = ?
AND substr(date, 1, 7) = ?
```

8. Query all-time spending and transaction count:

```sql
SELECT COALESCE(SUM(amount), 0) AS total,
       COUNT(*) AS count
FROM expenses
WHERE user_id = ?
```

9. Query up to five recent expenses:

```sql
SELECT date, category, description, amount
FROM expenses
WHERE user_id = ?
ORDER BY date DESC, id DESC
LIMIT 5
```

10. Pass only presentation-ready values to `profile.html`.

Every expense query must include `user_id` from the authenticated session.

---

## 3. Template Implementation

Create `templates/profile.html` extending `base.html`.

Use the existing Jinja block structure:

- `{% block title %}` for the profile page title
- `{% block content %}` for page content
- `{% block head %}` only if profile-specific CSS is necessary

### Header

Render:

- A compact `PROFILE` or `MY ACCOUNT` label
- `Welcome back`
- User name
- User email
- Personal account label
- Initial-letter avatar
- Logout link using `url_for("logout")`

Derive the avatar initial safely in Jinja. Do not display password or password hash.

### Summary cards

Render exactly three cards:

1. This month: monthly spending
2. Total spent: all-time spending
3. Transactions: expense count

Format every amount with the rupee symbol:

```jinja
₹{{ "%.2f"|format(monthly_total) }}
```

Zero values must render as `₹0.00` or another consistent two-decimal format.

### Recent expenses

Render a desktop table with:

- Date
- Description
- Category
- Amount

For blank descriptions, show `No description`.

For no expenses, render an empty state:

- `No expenses yet`
- `Start tracking your spending to see it here`

Do not link to `/expenses/add` because it remains a placeholder.

### Account details

Render:

- Name
- Email
- Account created date

Do not expose raw password or password-hash fields.

---

## 4. Styling

Update `static/css/style.css` with profile-specific classes.

Create styles for:

- Profile page section and container
- Header card
- Avatar
- Account identity details
- Summary card grid
- Summary values and labels
- Recent-expense card/table
- Empty state
- Logout button or link
- Mobile breakpoints

Reuse existing variables:

- `--paper`
- `--paper-card`
- `--accent`
- `--accent-light`
- `--border`
- `--radius-*`
- `--font-display`
- `--font-body`

Preserve the existing sticky navbar and footer behavior.

At narrow widths:

- Stack the profile header
- Use one-column summary cards
- Preserve table readability through wrapping or horizontal-safe overflow
- Keep logout and account actions accessible

---

## 5. Navigation

Update `templates/base.html` only if the profile link is not already clear.

Existing authenticated behavior should remain:

- Show `session["user_name"]`
- Show Logout
- Hide Sign in and Get started

Existing unauthenticated behavior should remain:

- Show Sign in
- Show Get started

No general navbar redesign is required.

---

## 6. Tests

Create `tests/test_profile.py` using the existing Flask test pattern.

Set up isolated users and expenses, clean test data after each test, and use `app.test_client()`.

Test:

1. Unauthenticated profile redirects to `/login`
2. Authenticated profile returns status 200
3. Profile contains the session user's name and email
4. Profile excludes another user's name and expenses
5. Monthly total includes only current-month user expenses
6. All-time total and count are correct
7. Recent expenses are newest first
8. Recent expense list contains at most five records
9. Empty expenses show zero totals and the empty state
10. Logout link is present
11. Session clearing after logout is already covered by login/logout tests

Do not couple tests to display text beyond stable labels and rupee values.

---

## 7. Verification

Run the focused tests:

```powershell
py -m pytest -q tests/test_profile.py
```

Run the complete suite:

```powershell
py -m pytest -q
```

Manually verify:

1. Unauthenticated `/profile` redirects to `/login`
2. Successful login redirects to `/profile`
3. Demo and registered users see their own data
4. Another user's expenses are absent
5. Empty expense state displays correctly
6. Desktop and mobile layouts are readable
7. Logout remains visible and clears the session

---

## 8. Definition of Done

- `/profile` rejects unauthenticated access
- The route uses only parameterized database queries
- The page is rendered by `templates/profile.html`
- Summary and recent-expense data belongs only to the session user
- Month, all-time total, and transaction count are correct
- Recent expenses are ordered and limited as specified
- Empty state and zero totals work
- Password data is never rendered
- Existing Spendly styles remain consistent
- Desktop and mobile layouts are readable
- Focused and full test suites pass
