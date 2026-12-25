# Spec Document

## 1. Overview

Implement authenticated deletion of an existing Spendly expense.

This step replaces the placeholder implementation for
`/expenses/<int:id>/delete`, exposes a delete action from the authenticated
profile expense history, and requires an explicit confirmation before deletion.

This specification depends on the database, authentication, profile, and
expense route implementations in:

- `.claude/specs/01-database.md`
- `.claude/specs/02-registration.md`
- `.claude/specs/03-login-and-logout.md`
- `.claude/specs/04-profile-page.md`
- `.claude/specs/05-backend-routes.md`
- `.claude/specs/06-date-filter-profile.md`
- `.claude/specs/07-add-expense.md`
- `.claude/specs/08-edit-expense.md`

No database schema change is required.

---

## 2. Scope

Update [app.py](../../app.py):

| Route | Methods | Purpose |
| --- | --- | --- |
| `/expenses/<int:id>/delete` | `POST` | Delete an expense owned by the session user |

Update as needed:

- [templates/profile.html](../../templates/profile.html)
- [static/css/style.css](../../static/css/style.css)
- Focused pytest coverage under [tests](../../tests)

Do not implement or change expense creation or editing behavior in this step.
Do not add charts, pagination, bulk deletion, soft deletion, or other expense
features.

---

## 3. Authentication and Ownership

The delete route must require an authenticated user.

Use the existing session convention:

```python
user_id = session.get("user_id")
```

For an anonymous request:

1. Redirect to `url_for("login")`.
2. Do not read or mutate expense data.
3. Do not reveal whether an expense identifier exists.

The route must delete only an expense matching both the expense ID and the
authenticated `user_id`. Use parameterized SQL containing both values:

```sql
DELETE FROM expenses
WHERE id = ? AND user_id = ?
```

If the session user ID no longer identifies an existing user:

1. Clear the stale session.
2. Redirect to `url_for("login")`.

If no expense matches both the supplied ID and the session user ID, return HTTP
404. This includes missing expenses and expenses owned by another user. Do not
expose or leak another user's expense values.

---

## 4. Route Behavior

### `POST /expenses/<int:id>/delete`

For an authenticated owner:

1. Require authentication.
2. Verify that the expense exists and belongs to the session user.
3. Delete the matching row using parameterized SQL.
4. Commit the transaction.
5. Redirect to `url_for("profile")`.

The route must not accept a `user_id` form field. The authenticated session
`user_id` is the only owner used in the delete query.

Direct `GET` requests to `/expenses/<int:id>/delete` must not delete an expense.
Prefer registering the route with `POST` only so Flask returns HTTP 405 for
`GET`.

---

## 5. Database Error Handling

Use `get_db()` for database access. Do not open a separate
`sqlite3.connect()` connection inside the route.

Before deletion, fetch the expense ID and owner with a parameterized
ownership query or verify the delete cursor row count. If no row is owned, return
HTTP 404.

For database errors:

1. Roll back the transaction.
2. Do not redirect as though deletion succeeded.
3. Return a clear application error or redirect to profile with an appropriate
   application-level message.
4. Do not expose database details or SQL statements.

The implementation may return HTTP 500 for an unexpected database integrity
error, but it must not silently report success.

---

## 6. Profile Delete Action

Update [templates/profile.html](../../templates/profile.html) so each owned
expense row includes an accessible delete action.

Use a small form with `POST` to the delete route:

```jinja
<form action="{{ url_for('delete_expense', id=expense['id']) }}" method="post"
      class="expense-delete-form">
    <button type="submit" class="expense-delete-link">Delete</button>
</form>
```

The profile page already filters expense rows by session `user_id`, so delete
actions must not be added to another user's rows.

The delete control must:

- Be displayed beside or adjacent to the existing edit action.
- Use clear, destructive-action styling that differs from edit.
- Include a browser confirmation prompt before submission.
- Use no inline JavaScript; an existing global JavaScript file may be used.

The browser confirmation text must clearly identify deletion, for example:
`Delete this expense? This action cannot be undone.`

No separate delete confirmation template is required. A confirmation dialog in
the browser is sufficient.

Keep existing profile summary cards and date filtering unchanged.

---

## 7. Styling

Update [static/css/style.css](../../static/css/style.css) only as needed.

Add or reuse styles for:

- Expense action container
- Edit and delete actions in the same table row
- Delete button appearance
- Destructive hover and focus states
- Responsive narrow-screen layouts

The delete button must remain keyboard accessible and must look and behave like
a control rather than an arbitrary text element.

Do not introduce CSS frameworks or new JavaScript dependencies.

---

## 8. Test Cases

Create focused pytest coverage under [tests](../../tests).

Use isolated users and expenses and clean test data after each test.

### Authentication

1. Anonymous `POST /expenses/<id>/delete` redirects to `/login`.
2. Anonymous delete requests do not remove an expense.
3. A stale session user ID is cleared and redirects to login.

### Owner Delete

4. An authenticated owner can delete a matching expense.
5. A successful delete commits and redirects to `/profile`.
6. The deleted row is absent from the database after redirect.
7. Deleting one expense does not delete other owned expenses.
8. Deleting one expense updates profile summary totals and transaction count.

### Ownership and Missing Expenses

9. Deleting another user's expense returns HTTP 404.
10. Deleting another user's expense does not mutate that expense.
11. Deleting a missing expense returns HTTP 404.
12. A submitted `user_id` cannot change delete ownership.

### HTTP and UI

13. `GET /expenses/<id>/delete` does not delete the expense.
14. The profile page includes a delete form for an owned expense.
15. The delete form posts to `/expenses/<expense-id>/delete`.
16. The delete control is accessible and uses a confirmation prompt.

---

## 9. Definition of Done

- [ ] `POST /expenses/<int:id>/delete` requires authentication.
- [ ] Deletion is limited to an expense owned by the session user.
- [ ] Anonymous and stale-session requests redirect to login.
- [ ] Missing and unauthorized expenses return 404.
- [ ] Successful deletes commit and redirect to `/profile`.
- [ ] Parameterized SQL is used for every delete and ownership query.
- [ ] Profile displays a delete action for owned expense rows.
- [ ] Delete actions use POST forms and browser confirmation.
- [ ] Existing add, edit, filtering, summary, and profile behavior remains intact.
- [ ] Focused delete-expense pytest coverage passes.
