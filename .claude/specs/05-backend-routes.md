# Backend Routes for Profile Expense Management

## 1. Overview

Implement the backend routes needed to manage expenses from the authenticated
Spendly profile page.

This step replaces the placeholder expense routes in `app.py` and adds:

- Expense creation
- Expense editing
- Expense deletion
- Session and ownership protection
- Server-side expense validation

This specification depends on the database, authentication, and profile
implementations from `.claude/specs/01-database.md`,
`.claude/specs/03-login-and-logout.md`, and
`.claude/specs/04-profile-page.md`.

---

## 2. Scope

Implement these route behaviors in `app.py`:

| Route | Methods | Purpose |
| --- | --- | --- |
| `/expenses/add` | `GET`, `POST` | Create an expense |
| `/expenses/<int:id>/edit` | `GET`, `POST` | Edit an expense owned by the session user |
| `/expenses/<int:id>/delete` | `POST` | Delete an expense owned by the session user |

Do not change the database schema. Do not implement charts, filtering,
pagination, or expense-history browsing in this step.

---

## 3. Authentication and Ownership Rules

Every expense route must require an authenticated user.

Use the same session convention established by login:

```python
user_id = session.get("user_id")
```

If `user_id` is absent:

1. Redirect to `url_for("login")`.
2. Do not read or mutate expense data.
3. Do not reveal whether an expense identifier exists.

Every expense query must include both the expense ID and the authenticated
`user_id`. Do not allow a user to view or mutate another user's expense.

If an expense belongs to another user or does not exist:

- Return HTTP 404
- Use `render_template("404.html")` only if a template is already created
- Otherwise, return a clear Flask HTTP 404 response

Do not expose expense details through edit or delete routes for unauthorized
users.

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

Do not accept arbitrary category strings from form input.

---

## 5. Add Expense Route

Update `/expenses/add` to support `GET` and `POST`.

```python
@app.route("/expenses/add", methods=["GET", "POST"])
def add_expense():
    ...
```

### GET

- Require authentication.
- Render an expense form.
- Use an existing or newly created template such as
  `templates/add_expense.html`.
- Pass the fixed category list to the template.
- Pass no persistent error or submitted values unless a failed submission
  is being rendered.

### POST

Read these form fields:

- `amount`
- `category`
- `date`
- `description`

Normalize submitted values carefully:

- Trim `amount`
- Trim `category`
- Trim `date`
- Trim `description`

Use `request.form.get("...", "")`.

### Validation

Reject a submission if:

- `amount` is missing or not numeric.
- `amount` is zero or negative.
- `category` is missing or not in the fixed category list.
- `date` is missing or not in strict `YYYY-MM-DD` format.
- `description` exceeds 255 characters.

Use Python's `decimal.Decimal` or `float` consistently only after validating
the amount. Store the database value as a SQLite `REAL`.

Do not convert a valid decimal amount to an integer.

For a valid date, use `datetime.strptime(date_value, "%Y-%m-%d").strftime`
only for validation or convert no further than needed. The application must
not accept values that parse without strict format matching.

For validation failures:

- Render HTTP 200.
- Preserve valid submitted values.
- Pass a clear `error` template variable.
- Preserve the fixed category list.
- Do not insert the expense.

### Successful Add

Insert a parameterized row:

```sql
INSERT INTO expenses (user_id, amount, category, date, description)
VALUES (?, ?, ?, ?, ?)
```

Then:

1. Commit the transaction.
2. Redirect to `url_for("profile")`.

Do not use the session user name or any submitted user ID.

---

## 6. Edit Expense Route

Update `/expenses/<int:id>/edit` to support `GET` and `POST`.

```python
@app.route("/expenses/<int:id>/edit", methods=["GET", "POST"])
def edit_expense(id):
    ...
```

Require authentication and fetch only an expense matching both:

```sql
SELECT id, amount, category, date, description
FROM expenses
WHERE id = ? AND user_id = ?
```

If no matching expense exists, return an HTTP 404 response.

### GET

- Render an edit form with the existing expense values.
- Pass the fixed category list.
- Mark the existing category as selected in the template.

### POST

- Apply the same amount, category, date, and description validation as add.
- Preserve submitted values if validation fails.
- Update only the matching owned expense:

```sql
UPDATE expenses
SET amount = ?, category = ?, date = ?, description = ?
WHERE id = ? AND user_id = ?
```

- Commit on success.
- Redirect to `url_for("profile")`.

Do not change `user_id`, `id`, or `created_at`.

---

## 7. Delete Expense Route

Update `/expenses/<int:id>/delete` to support `POST` only.

```python
@app.route("/expenses/<int:id>/delete", methods=["POST"])
def delete_expense(id):
    ...
```

- Require authentication.
- Verify the expense belongs to the session user.
- Return HTTP 404 for missing or unauthorized expenses.
- Delete only with parameterized SQL:

```sql
DELETE FROM expenses
WHERE id = ? AND user_id = ?
```

- Commit on success.
- Redirect to `url_for("profile")`.

Do not support deletion through `GET`. Do not accept a submitted user ID.

---

## 8. Template Requirements

Create or update templates using Jinja inheritance from `base.html`.

Potential add and edit templates:

- `templates/add_expense.html`
- `templates/edit_expense.html`

Both templates must:

- Use `error` for validation feedback.
- Preserve submitted form values.
- Include the fixed category options.
- Use the rupee symbol or expense-domain labels consistently.
- Submit to the matching Flask route with `url_for()`.
- Link back to `/profile`.

The profile page must expose accessible expense actions only for
authenticated users:

- Add expense link to `/expenses/add`
- Edit expense link to `/expenses/<id>/edit`
- Delete expense form to `/expenses/<id>/delete`

The delete control must use `method="POST"` and prevent accidental deletion
where practical, such as a browser confirmation.

Do not add any add/edit/delete action to a template for a user who cannot
access the route.

---

## 9. Database Access

- Use `get_db()` for every database operation.
- Do not open direct `sqlite3.connect()` calls in routes.
- Use parameterized SQL only.
- Commit successful insert, update, or delete operations.
- Roll back on `sqlite3.IntegrityError` or other database integrity failures
  and return a clear validation/application error.
- Keep foreign-key enforcement and the existing database teardown unchanged.

---

## 10. Test Cases

Create or update focused pytest tests for expense routes.

Use isolated users and expenses and clean test data after each test.

### Authentication

1. Anonymous `GET /expenses/add` redirects to `/login`.
2. Anonymous `POST /expenses/add` redirects to `/login`.
3. Anonymous edit and delete routes redirect to `/login`.

### Add

4. `GET /expenses/add` renders status 200 for an authenticated user.
5. Valid POST inserts an expense owned by the session user.
6. Invalid amount is rejected and no row is inserted.
7. Negative or zero amount is rejected.
8. Unknown category is rejected.
9. Invalid date format is rejected.
10. Description over 255 characters is rejected.
11. Submitted values remain visible after validation failure.
12. Successful add redirects to `/profile`.

### Edit

13. Authenticated owner can view the edit page.
14. Editing an owned expense updates the allowed fields.
15. Editing succeeds only for the session owner.
16. Editing another user's expense returns 404.
17. Editing a missing expense returns 404.
18. Invalid edit submission preserves values and does not update the database.
19. Edit does not change `user_id`, `id`, or `created_at`.

### Delete

20. Authenticated owner can delete an owned expense.
21. Deleting another user's expense returns 404.
22. Deleting a missing expense returns 404.
23. `GET /expenses/<id>/delete` is not supported.
24. Successful delete redirects to `/profile`.

---

## 11. Definition of Done

- [ ] `/expenses/add` supports authenticated GET and POST.
- [ ] `/expenses/<id>/edit` supports authenticated GET and POST.
- [ ] `/expenses/<id>/delete` supports authenticated POST only.
- [ ] Anonymous users are redirected to login.
- [ ] A user cannot access or mutate another user's expense.
- [ ] Missing and unauthorized expense lookups return 404.
- [ ] Amount, category, date, and description validation is server-side.
- [ ] Fixed expense categories are enforced.
- [ ] Successful mutations update only the authenticated user's data.
- [ ] Parameterized SQL is used for every expense query.
- [ ] Profile links and forms expose add, edit, and delete actions.
- [ ] Successful mutations redirect to `/profile`.
- [ ] Add, edit, and delete routes have focused pytest coverage.
- [ ] Existing landing, authentication, database, profile, and logout behavior remains intact.
