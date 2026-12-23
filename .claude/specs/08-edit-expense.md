# Spec Document

## 1. Overview

Implement editing for an existing Spendly expense.

This step adds authenticated GET and POST handling to
`/expenses/<int:id>/edit`, creates an edit-expense template, and exposes an
edit action from the authenticated profile expense history.

This specification depends on the database, authentication, profile, and
expense route implementations in:

- `.claude/specs/01-database.md`
- `.claude/specs/03-login-and-logout.md`
- `.claude/specs/04-profile-page.md`
- `.claude/specs/05-backend-routes.md`
- `.claude/specs/06-date-filter-profile.md`

No database schema change is required.

---

## 2. Scope

Update [app.py](/C:/Users/Swati%20Medhi/OneDrive/Desktop/expense-tracker/app.py):

| Route | Methods | Purpose |
| --- | --- | --- |
| `/expenses/<int:id>/edit` | `GET`, `POST` | Display or update an expense owned by the session user |

Create:

- `templates/edit_expense.html`

Update as needed:

- `templates/profile.html`
- `static/css/style.css`
- Focused pytest coverage under `tests/`

Do not implement or change expense creation or deletion behavior in this step.
Do not add charts, pagination, or filtering behavior beyond existing profile
features.

---

## 3. Authentication and Ownership

The edit route must require an authenticated user.

Use the existing session convention:

```python
user_id = session.get("user_id")
```

For an anonymous request:

1. Redirect to `url_for("login")`.
2. Do not read or mutate expense data.
3. Do not reveal whether an expense identifier exists.

The route must fetch and update only an expense matching both the expense ID
and authenticated `user_id`.

Use parameterized SQL containing both values:

```sql
SELECT id, amount, category, date, description
FROM expenses
WHERE id = ? AND user_id = ?
```

If no matching expense exists, including an expense owned by another user,
return HTTP 404. Do not render or leak the other user's expense values.

If the session user ID no longer identifies an existing user, clear the session
and redirect to login.

---

## 4. Fixed Categories

The editable category must be one of these fixed values:

- `Food`
- `Transport`
- `Bills`
- `Health`
- `Entertainment`
- `Shopping`
- `Other`

Do not accept category strings outside this list.

The edit template must render these categories as options and mark the existing
expense category as selected.

---

## 5. `GET /expenses/<int:id>/edit`

For an authenticated request:

1. Require authentication.
2. Query the expense using its ID and session `user_id`.
3. Return 404 if the expense is missing or belongs to another user.
4. Render `edit_expense.html` with:
   - The existing expense values
   - The fixed category list
   - No persistent error

The form must allow editing:

- `amount`
- `category`
- `date`
- `description`

The form must not expose or allow changing:

- `id`
- `user_id`
- `created_at`

The template must include a link back to `/profile`.

---

## 6. `POST /expenses/<int:id>/edit`

Read these form fields using `request.form.get("...", "")`:

- `amount`
- `category`
- `date`
- `description`

Trim whitespace from each submitted value. For `description`, preserve interior
whitespace but trim leading and trailing whitespace.

Before rendering an error, verify that the submitted expense exists and belongs
to the authenticated session user. Do not let validation failures reveal whether
an expense belongs to another user.

---

## 7. Server-Side Validation

Apply validation to POST submissions in this order:

### Amount

- Reject missing, blank, or non-numeric values.
- Reject zero and negative values.
- Accept positive decimal values.
- Do not silently convert valid decimal input to an integer.
- Store the value in SQLite as a `REAL`.
- Use `Decimal` or another consistently applied numeric validation approach.

### Category

- Reject missing categories.
- Reject arbitrary category strings.
- Accept only the fixed category list from section 4.

### Date

- Reject missing or blank dates.
- Accept only real calendar dates in strict `YYYY-MM-DD` format.
- Use `datetime.strptime(date_value, "%Y-%m-%d")` and require the formatted
  result to equal the submitted value.
- Examples of invalid values include `2026-2-01`, `2026-02-30`, and `abc`.

### Description

- Allow an empty description.
- Reject descriptions exceeding 255 characters.
- Store a blank description as an empty string or `None`, consistently with
  the existing expense data conventions.

For every validation failure:

- Return HTTP 200.
- Render `edit_expense.html`.
- Provide a clear `error` template variable.
- Preserve valid submitted values in the form.
- Preserve the fixed category list.
- Mark the submitted category as selected when it is valid or recognizable.
- Do not execute an update or commit.

---

## 8. Successful Update

After validation and ownership verification:

```sql
UPDATE expenses
SET amount = ?, category = ?, date = ?, description = ?
WHERE id = ? AND user_id = ?
```

Then:

1. Commit the transaction.
2. Redirect to `url_for("profile")`.

Do not change:

- Expense ID
- `user_id`
- `created_at`

Use `get_db()` for database access. Do not open a separate
`sqlite3.connect()` connection inside the route.

Use parameterized SQL for every read and update.

---

## 9. Database Error Handling

Wrap the update operation in appropriate SQLite error handling.

If an integrity error occurs:

1. Roll back the transaction.
2. Render the edit template with a clear application error.
3. Preserve submitted values.
4. Do not execute a commit.

Database errors must not expose sensitive database details or allow arbitrary
user input to be included in SQL.

---

## 10. Template Requirements

Create `templates/edit_expense.html` using Jinja inheritance from `base.html`.

The template must:

- Display a clear edit-expense heading.
- Accept and preserve `amount`, `category`, `date`, and `description`.
- Render fixed category options.
- Mark the existing or submitted category as selected.
- Display `error` with accessible feedback.
- Submit using `POST` to `url_for("edit_expense", id=expense["id"])`.
- Link back to `/profile`.
- Use the rupee symbol or existing Spendly expense-domain labels.
- Retain the existing responsive and visual conventions.

The template must not expose any other user's data.

---

## 11. Profile Edit Action

Update [templates/profile.html](/C:/Users/Swati%20Medhi/OneDrive/Desktop/expense-tracker/templates/profile.html)
only as needed to expose editing for the authenticated user's expenses.

Each visible expense row should include an edit link:

```text
/expenses/<expense-id>/edit
```

Use `url_for("edit_expense", id=expense["id"])`.

Do not add edit links to expenses that belong to another user. Since profile
queries already filter by session `user_id`, the list may safely expose edit
actions for the returned rows.

Keep existing profile summary cards and date filtering unchanged.

---

## 12. Styling

Update [static/css/style.css](/C:/Users/Swati%20Medhi/OneDrive/Desktop/expense-tracker/static/css/style.css)
only as needed.

Add or reuse styles for:

- Edit form container
- Form fields and labels
- Category select
- Validation/error text
- Submit action
- Back-to-profile link
- Responsive narrow-screen layouts

Do not introduce JavaScript dependencies.

---

## 13. Test Cases

Create focused pytest coverage under `tests/`.

Use isolated users and expenses and clean test data after each test.

### Authentication

1. Anonymous `GET /expenses/<id>/edit` redirects to `/login`.
2. Anonymous `POST /expenses/<id>/edit` redirects to `/login`.

### Owner GET

3. An authenticated owner receives HTTP 200.
4. The edit page contains the existing expense values.
5. The existing category is selected.
6. Fixed category options are available.

### Owner POST

7. A valid update changes only the editable fields.
8. A valid update commits and redirects to `/profile`.
9. Name/ID/created timestamp fields are unchanged.
10. Decimal amounts are stored correctly.

### Validation

11. Missing or non-numeric amounts are rejected.
12. Zero and negative amounts are rejected.
13. Unknown categories are rejected.
14. Missing and malformed dates are rejected.
15. Impossible calendar dates are rejected.
16. Descriptions longer than 255 characters are rejected.
17. Validation returns HTTP 200 with a clear error.
18. Validation preserves submitted form values.
19. Validation does not update the database.

### Ownership and Missing Expenses

20. Editing another user's expense returns 404 on GET.
21. Editing another user's expense returns 404 on POST.
22. Editing a missing expense returns 404 on GET.
23. Editing a missing expense returns 404 on POST.
24. Cross-user POST does not mutate either user's expense.

### Profile Integration

25. An owned expense row includes an edit action.
26. The edit action links to the correct expense ID.

---

## 14. Definition of Done

- [ ] `GET /expenses/<id>/edit` renders an owned expense.
- [ ] `POST /expenses/<id>/edit` validates and updates an owned expense.
- [ ] Anonymous users are redirected to login.
- [ ] Missing and unauthorized expenses return 404.
- [ ] Amount, category, date, and description are validated on the server.
- [ ] Fixed expense categories are enforced.
- [ ] Valid updates change only allowed expense fields.
- [ ] Validation failures preserve submitted values and show a clear error.
- [ ] Successful updates commit and redirect to `/profile`.
- [ ] Parameterized SQL is used for every edit query.
- [ ] `edit_expense.html` uses Jinja inheritance and existing visual conventions.
- [ ] Profile displays edit actions for owned expense rows.
- [ ] Focused edit-expense pytest coverage passes.
- [ ] Existing login, profile, filtering, add, and delete behavior remains intact.
