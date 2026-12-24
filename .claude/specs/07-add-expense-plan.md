# Implementation Plan: Add Expense

## 1. Target Files

Files expected to change:

- `app.py`
- `templates/profile.html`
- `templates/add_expense.html`
- `static/css/style.css`
- `tests/test_add_expense.py`

No database schema or migration is required.

Use [07-add-expense.md](/C:/Users/Swati%20Medhi/OneDrive/Desktop/expense-tracker/.claude/specs/07-add-expense.md)
as the feature specification and preserve the repository conventions in
[copilot-instructions.md](/C:/Users/Swati%20Medhi/OneDrive/Desktop/expense-tracker/.github/copilot-instructions.md).

---

## 2. Route Update

Update `add_expense()` in `app.py`:

1. Replace the placeholder `/expenses/add` route.
2. Add support for both `GET` and `POST`.
3. Read `session["user_id"]`.
4. Redirect unauthenticated users to `url_for("login")`.
5. Verify that the session user still exists.
6. Clear stale sessions and redirect to login if the user is missing.
7. Render `add_expense.html` for `GET` requests.
8. Pass `EXPENSE_CATEGORIES` to the template.

Do not open a direct SQLite connection in the route. Use `get_db()`.

---

## 3. Add Form Fields

For `POST /expenses/add`, read and trim:

- `amount`
- `category`
- `date`
- `description`

Use `request.form.get("...", "")`.

Pass submitted values back to the template after validation failures:

- `amount`
- `category_value`
- `date_value`
- `description`

The template must not accept or expose a submitted user ID.

---

## 4. Validation Sequence

Apply validation in this order:

1. Convert `amount` with `Decimal`.
2. Reject missing, non-numeric, infinite, zero, or negative amounts.
3. Reject missing or unknown categories.
4. Reject missing dates.
5. Parse dates strictly with `datetime.strptime(value, "%Y-%m-%d")`.
6. Require `parsed_date.strftime("%Y-%m-%d") == date_value`.
7. Reject descriptions longer than 255 characters.

For each failure:

- Render HTTP 200.
- Render `add_expense.html`.
- Pass a clear `error`.
- Preserve submitted values.
- Pass the fixed category list.
- Do not execute an insert or commit.

Use the existing edit-expense implementation as the immediate validation
pattern, while preserving add-specific field and route behavior.

---

## 5. Insert Behavior

For valid input:

```sql
INSERT INTO expenses (user_id, amount, category, date, description)
VALUES (?, ?, ?, ?, ?)
```

Use:

- The session `user_id`
- The validated numeric amount converted to a float for SQLite `REAL`
- The submitted fixed category
- The strict `YYYY-MM-DD` date
- The trimmed description

After a successful insert:

1. Commit the transaction.
2. Redirect to `url_for("profile")`.

On `sqlite3.IntegrityError`:

1. Roll back.
2. Render the add form with HTTP 200.
3. Preserve submitted values.
4. Return `The expense could not be added.`.
5. Do not expose database details.

---

## 6. Template Implementation

Create [templates/add_expense.html](/C:/Users/Swati%20Medhi/OneDrive/Desktop/expense-tracker/templates/add_expense.html)
by extending `base.html`.

Use the existing Jinja block structure:

- `{% block title %}`
- `{% block content %}`

The template should include:

- Add-expense heading and subtitle.
- Accessible amount, category, date, and description fields.
- Fixed category options from `categories`.
- The submitted category as selected after validation failure.
- Preserved amount, date, and description values after validation failure.
- An `error` role/alert block.
- A `POST` form targeting `url_for("add_expense")`.
- A back-to-profile link.
- Existing rupee/personal-finance visual conventions.

Do not include a user ID field.

---

## 7. Profile Integration

Update [templates/profile.html](/C:/Users/Swati%20Medhi/OneDrive/Desktop/expense-tracker/templates/profile.html)
only to expose an add-expense action:

```jinja
<a href="{{ url_for('add_expense') }}">Add expense</a>
```

Placement options:

- A compact action beside the recent-expenses heading.
- A link in the empty-expense state.

Keep existing profile summary cards and date filtering unchanged.

---

## 8. Styling

Update [static/css/style.css](/C:/Users/Swati%20Medhi/OneDrive/Desktop/expense-tracker/static/css/style.css)
as needed:

- Reuse existing auth-card/form styles where possible.
- Add or reuse expense-form layout styles.
- Style the category select, validation error, submit action, and back link.
- Preserve responsive behavior for narrow screens.
- Do not add JavaScript.

Avoid unrelated redesign of the landing, login, or profile pages.

---

## 9. Focused Tests

Create [tests/test_add_expense.py](/C:/Users/Swati%20Medhi/OneDrive/Desktop/expense-tracker/tests/test_add_expense.py)
using isolated users and expenses.

Follow the existing test fixtures and cleanup pattern in
[test_edit_expense.py](/C:/Users/Swati%20Medhi/OneDrive/Desktop/expense-tracker/tests/test_edit_expense.py).

Cover:

1. Anonymous `GET` redirects to login.
2. Anonymous `POST` redirects to login.
3. Authenticated `GET` returns status 200 and all fixed categories.
4. Valid `POST` creates an owned expense and redirects to profile.
5. Decimal amount storage remains correct.
6. Missing/non-numeric/zero/negative/non-finite amounts are rejected.
7. Unknown categories are rejected.
8. Missing/malformed/impossible dates are rejected.
9. Descriptions over 255 characters are rejected.
10. Validation preserves submitted values and no row is inserted.
11. Submitted user IDs cannot change ownership.
12. Profile exposes an add-expense action.

Clean up test-created users and expenses after each test.

---

## 10. Verification Sequence

Run focused checks first:

```powershell
py -m pytest -q tests/test_add_expense.py
```

Then run the complete suite:

```powershell
py -m pytest -q
```

Manual verification:

1. Log in.
2. Open `/expenses/add`.
3. Submit valid data.
4. Confirm the record appears in `/profile`.
5. Submit invalid amount, category, date, and description values.
6. Confirm no row is inserted and values remain visible.
7. Visit `/expenses/add` while logged out.
8. Confirm redirect to `/login`.
9. Verify narrow-screen and desktop layouts.

---

## 11. Guardrails

- Do not change the database schema.
- Do not add a new authentication system.
- Do not accept a submitted user ID.
- Do not concatenate form values into SQL.
- Do not mutate another user's data.
- Do not change profile summary calculations.
- Do not change existing date-filter behavior.
- Do not alter the edit or delete routes unless a direct regression requires it.
- Keep successful mutations tied to the authenticated session user.
