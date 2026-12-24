# Spec Document

## 1. Overview

Implement authenticated expense creation for Spendly.

This step replaces the placeholder implementation for
`/expenses/add`, creates an add-expense form, and exposes the route from the
authenticated profile page.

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
| `/expenses/add` | `GET`, `POST` | Create an expense owned by the session user |

Create [templates/add_expense.html](/C:/Users/Swati%20Medhi/OneDrive/Desktop/expense-tracker/templates/add_expense.html)
using Jinja inheritance from `base.html`.

Update [templates/profile.html](/C:/Users/Swati%20Medhi/OneDrive/Desktop/expense-tracker/templates/profile.html)
only as needed to expose an add-expense action to authenticated users.

Update [static/css/style.css](/C:/Users/Swati%20Medhi/OneDrive/Desktop/expense-tracker/static/css/style.css)
only as needed for the add-expense form and profile action.

---

## 3. Authentication and Ownership

Every request to `/expenses/add` must require an authenticated user.

Use the existing session convention:

```python
user_id = session.get("user_id")
```

If `user_id` is absent:

1. Redirect to `url_for("login")`.
2. Do not read or mutate expense data.

If the session ID does not belong to an existing user:

1. Clear the stale session.
2. Redirect to `url_for("login")`.

Use the authenticated `user_id` as the expense owner. Never accept or use a
submitted user ID.

---

## 4. Fixed Categories

The expense category must be one of these values:

- `Food`
- `Transport`
- `Bills`
- `Health`
- `Entertainment`
- `Shopping`
- `Other`

Re-use `EXPENSE_CATEGORIES` already defined in `app.py`. Do not accept arbitrary
category strings submitted in the form.

---

## 5. Route Behavior

### A. `GET /expenses/add`

- Require authentication.
- Render `add_expense.html`.
- Pass `categories=EXPENSE_CATEGORIES`.
- Pass no persistent error or submitted values unless a failed submission is
  being rendered.
- Return HTTP 200.

### B. `POST /expenses/add`

Read these form fields with `request.form.get("...", "")`:

- `amount`
- `category`
- `date`
- `description`

Normalize submitted values:

- Trim `amount`
- Trim `category`
- Trim `date`
- Trim `description`

---

## 6. Server-Side Validation

Reject a submission if:

- `amount` is missing or not numeric.
- `amount` is zero or negative.
- `amount` is infinite or otherwise not finite.
- `category` is missing or not in the fixed category list.
- `date` is missing or not a real date in strict `YYYY-MM-DD` format.
- `description` exceeds 255 characters.

Use `Decimal` or `float` consistently after validation. Store the database
value as a SQLite `REAL`. Do not convert a valid decimal amount to an integer.

For dates, use `datetime.strptime(date_value, "%Y-%m-%d")` and require:

```python
parsed_date.strftime("%Y-%m-%d") == date_value
```

This rejects values such as `2026-2-01` and `2026-02-30`.

For validation failures:

- Render `add_expense.html` with HTTP 200.
- Pass a clear `error` template variable.
- Preserve submitted values.
- Preserve the fixed category list.
- Mark the submitted category as selected.
- Do not insert an expense.

Suggested error styles:

- Amount: `Please enter an amount greater than zero.`
- Category: `Please select a valid category.`
- Date: `Please enter a valid date in YYYY-MM-DD format.`
- Description: `Description must be 255 characters or fewer.`

---

## 7. Successful Add

Insert a parameterized expense:

```sql
INSERT INTO expenses (user_id, amount, category, date, description)
VALUES (?, ?, ?, ?, ?)
```

On success:

1. Commit the transaction.
2. Redirect to `url_for("profile")`.

Use only the authenticated session `user_id`. Do not use a submitted user ID.

For database integrity failures:

1. Roll back the transaction.
2. Render the add template with HTTP 200.
3. Preserve submitted values.
4. Show a clear application error such as `The expense could not be added.`
5. Do not expose database details.

---

## 8. Database Access

- Use `get_db()` for every database operation.
- Do not open direct `sqlite3.connect()` calls inside routes.
- Use parameterized SQL for every query.
- Commit successful inserts.
- Roll back on `sqlite3.IntegrityError` or other database integrity failures.
- Keep existing foreign-key enforcement and database teardown unchanged.

---

## 9. Template Requirements

Create [templates/add_expense.html](/C:/Users/Swati%20Medhi/OneDrive/Desktop/expense-tracker/templates/add_expense.html)
using Jinja inheritance from `base.html`.

The template must:

- Display a clear add-expense heading.
- Accept `amount`, `category`, `date`, and `description`.
- Render fixed category options.
- Mark the submitted or selected category.
- Display `error` with accessible feedback.
- Submit with `POST` to `url_for("add_expense")`.
- Link back to `/profile`.
- Use the rupee symbol or existing Spendly expense-domain labels.
- Retain the existing responsive and visual conventions.

Recommended form fields:

- Amount, with a positive numeric constraint and two decimal steps.
- Category, using a select element.
- Date, using a date input.
- Description, using an input or textarea with a 255-character limit.

The template must not expose another user's data or accept a user ID field.

---

## 10. Profile Integration

Update [templates/profile.html](/C:/Users/Swati%20Medhi/OneDrive/Desktop/expense-tracker/templates/profile.html)
only as needed to add an accessible add-expense action:

```jinja
<a href="{{ url_for('add_expense') }}">Add expense</a>
```

The action should be visible only inside the authenticated profile page.
The existing profile summary cards and date filtering must remain unchanged.

If an empty recent-expense state is rendered, it may include an add-expense
link that points to `url_for("add_expense")`.

---

## 11. Styling

Update [static/css/style.css](/C:/Users/Swati%20Medhi/OneDrive/Desktop/expense-tracker/static/css/style.css)
only as needed.

Add or reuse styles for:

- Add-expense form container
- Form fields and labels
- Category select
- Validation/error text
- Submit action
- Back-to-profile link
- Add-expense profile action
- Responsive narrow-screen layouts

Do not introduce JavaScript dependencies.

---

## 12. Test Cases

Create focused pytest coverage under [tests/](/C:/Users/Swati%20Medhi/OneDrive/Desktop/expense-tracker/tests).

Use isolated users and expenses and clean test data after each test.

### Authentication

1. Anonymous `GET /expenses/add` redirects to `/login`.
2. Anonymous `POST /expenses/add` redirects to `/login`.

### Owner GET

3. An authenticated user receives HTTP 200.
4. The add page contains the add-expense heading.
5. All fixed category options are available.

### Owner POST

6. A valid POST inserts an expense owned by the session user.
7. A valid POST commits and redirects to `/profile`.
8. Submitted description whitespace is trimmed before storage.
9. Decimal amounts are stored correctly.

### Validation

10. Missing or non-numeric amounts are rejected.
11. Zero and negative amounts are rejected.
12. Infinite or non-finite amounts are rejected.
13. Missing and unknown categories are rejected.
14. Missing and malformed dates are rejected.
15. Impossible calendar dates are rejected.
16. Descriptions longer than 255 characters are rejected.
17. Validation returns HTTP 200 with a clear error.
18. Validation preserves submitted form values.
19. Validation does not insert a database row.

### Ownership

20. A submitted user ID cannot change the expense owner.
21. The inserted expense always uses the authenticated session user ID.
22. Another user's session cannot create an expense for a different user.

### Profile Integration

23. The authenticated profile page includes an add-expense action.
24. The add-expense action links to the correct route.

---

## 13. Definition of Done

- [ ] `GET /expenses/add` renders an authenticated expense form.
- [ ] `POST /expenses/add` validates and inserts an owned expense.
- [ ] Anonymous users are redirected to login.
- [ ] Stale user sessions clear and redirect to login.
- [ ] Amount, category, date, and description are validated on the server.
- [ ] Fixed expense categories are enforced.
- [ ] Valid inserts commit and redirect to `/profile`.
- [ ] Validation failures preserve submitted values and show a clear error.
- [ ] Parameterized SQL is used for every add-expense query.
- [ ] `add_expense.html` uses Jinja inheritance and existing visual conventions.
- [ ] Profile displays an add-expense action for authenticated users.
- [ ] Focused add-expense pytest coverage passes.
- [ ] Existing login, profile, filtering, edit, and delete behavior remains intact.
