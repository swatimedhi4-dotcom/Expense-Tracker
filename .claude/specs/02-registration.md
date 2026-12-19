# Spec Document

## 1. Overview

Implement the complete account registration workflow for Spendly.

This step adds POST handling to the existing `/register` route, validates user input, stores a securely hashed password in SQLite, and sends successful users to the login page.

This specification depends on the database foundation in `.claude/specs/01-database.md`.

---

## 2. Depends on

- Database schema in `database/db.py`
- `get_db()` must return a SQLite connection with `sqlite3.Row` and foreign-key enforcement enabled
- The existing registration template and field names

---

## 3. Routes

### A. `GET /register`

- Continue rendering `register.html`
- Pass no error value on a normal request
- Preserve the existing form fields:
  - `name`
  - `email`
  - `password`

### B. `POST /register`

- Read form values with `request.form`
- Return HTTP 200 with `register.html` and an `error` message for validation failures
- Insert a valid user and redirect to `/login`
- Use the Flask `redirect()` and `url_for()` helpers

The existing `register` route must support both methods:

```python
@app.route("/register", methods=["GET", "POST"])
def register():
    ...
```

---

## 4. Input Validation

Validate and normalize values in this order:

1. Trim whitespace from `name`
2. Trim whitespace and convert `email` to lowercase
3. Keep `password` unchanged
4. Return an error if `name` is empty
5. Return an error if `email` is empty or not in a valid email format
6. Return an error if `password` is fewer than 8 characters

Use an appropriate validation approach such as `email.strip().lower()` and a simple regular expression or clear format check. Do not rely only on HTML `required` attributes.

All validation failures must:

- Render `register.html`
- Return HTTP 200
- Pass a clear user-facing `error` value
- Preserve the submitted name and email in the form

---

## 5. Duplicate Email Handling

Before inserting, query for an existing user by normalized email:

```sql
SELECT id FROM users WHERE email = ?
```

If a row exists:

- Do not insert
- Render `register.html`
- Return an error similar to: `An account with this email already exists`

The route must also handle a possible `sqlite3.IntegrityError` raised by the database unique constraint and show the same duplicate-email error.

Parameterize all SQL. Never concatenate form values into SQL.

---

## 6. Password Handling

- Use `werkzeug.security.generate_password_hash`
- Never store or log the plain-text password
- Pass the generated hash to the database
- Use the library's default secure password-hashing configuration

---

## 7. Database Changes

No schema change is required.

Insert a user using the existing `users` table:

```sql
INSERT INTO users (name, email, password_hash)
VALUES (?, ?, ?)
```

After a successful insert:

- Call `commit()`
- Redirect to `url_for("login")`

Database access must use `get_db()` rather than opening a separate connection inside the route.

---

## 8. Files to Change

- `app.py`
  - Import `request`, `redirect`, and `url_for`
  - Update `register()` to handle GET and POST
- `templates/register.html`
  - Preserve submitted `name` and `email` values after an error
  - Keep the existing field names and error display

---

## 9. Files to Create

- `tests/test_registration.py` is optional but recommended
- No new static assets or database files

---

## 10. Dependencies

No new package is required.

Use existing dependencies:

- Flask `request`, `render_template`, `redirect`, and `url_for`
- Werkzeug `generate_password_hash`
- SQLite through `database/db.py`

---

## 11. Implementation Rules

- Keep database access in `app.py` consistent with `get_db()`
- Use parameterized SQL for every query
- Trim values before validation and storage
- Normalize email addresses to lowercase
- Hash passwords before database insertion
- Commit successful registrations
- Do not commit on validation or duplicate-email failures
- Do not introduce authentication sessions in this step
- Leave login, logout, profile, and expense routes unchanged

---

## 12. Expected Behavior

### Valid registration

- A new row is inserted into `users`
- The password is stored only as a Werkzeug password hash
- The route redirects to the login page
- Repeated registration with the same email creates no duplicate row

### Missing or invalid fields

- Empty name shows a clear name error
- Empty or malformed email shows a clear email error
- Password shorter than 8 characters shows a clear password error
- No database row is inserted

### Duplicate email

- Existing email, regardless of submitted capitalization, is treated as duplicate
- The route does not raise an unhandled SQLite or Flask error

---

## 13. Test Cases

Add focused Flask tests where the repository test setup is available.

1. `GET /register` returns status 200 and includes the registration form
2. Valid POST inserts a user and redirects to `/login`
3. Stored password is hashed and passes `check_password_hash`
4. Email is normalized to lowercase
5. Duplicate email returns the registration page with an error
6. Duplicate email matching different capitalization is rejected
7. Empty name is rejected
8. Malformed email is rejected
9. Password shorter than 8 characters is rejected
10. Invalid submissions do not insert a user

---

## 14. Definition of Done

- [ ] `GET /register` continues to render correctly
- [ ] `POST /register` validates name, email, and password
- [ ] Values are trimmed and email is lowercase
- [ ] Plain-text passwords are never stored
- [ ] Duplicate emails are detected before and during insertion
- [ ] Valid registrations insert and commit exactly one user
- [ ] Successful registration redirects to the login route
- [ ] Invalid submissions re-render the registration page with a clear error
- [ ] Submitted name and email remain visible after an error
- [ ] Existing placeholders remain unchanged
