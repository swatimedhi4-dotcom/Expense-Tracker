# Spec Document

## 1. Overview

Implement the login and logout workflow for Spendly.

This step adds POST handling to the existing `/login` route, creates authenticated Flask sessions, and implements `/logout` so users can sign out.

This specification depends on the database and registration workflows in `.claude/specs/01-database.md` and `.claude/specs/02-registration.md`.

---

## 2. Depends on

- The `users` table with `id`, `name`, `email`, and `password_hash` columns
- `get_db()` must return a SQLite connection with `sqlite3.Row`
- Werkzeug password helpers
- The existing login template and field names
- Flask session support

---

## 3. Routes

### A. `GET /login`

- Continue rendering `login.html`
- Pass no error value on a normal request
- Preserve the existing form field names:
  - `email`
  - `password`

### B. `POST /login`

- Read form values with `request.form`
- Normalize submitted email by trimming whitespace and converting it to lowercase
- Look up the user by normalized email
- Verify the submitted password with `check_password_hash`
- On success:
  - Store `user_id` and `user_name` in the Flask session
  - Redirect to `/profile`
- On failure:
  - Render `login.html`
  - Return HTTP 200
  - Pass `error="Invalid email or password."`

The existing `login` route must support both methods:

```python
@app.route("/login", methods=["GET", "POST"])
def login():
    ...
```

### C. `GET /logout`

- Remove the user session by clearing `session`
- Redirect to `/login`

The logout route must not be a placeholder after implementation.

---

## 4. Session Configuration

- Set `app.secret_key` with a development-only secret for Flask session signing
- Keep the secret in app configuration rather than exposing passwords or sensitive data
- Store only these session values after successful login:
  - `session["user_id"]`
  - `session["user_name"]`
- Do not store passwords or password hashes in the session

---

## 5. Input and Authentication Handling

Login validation must:

1. Trim and lowercase the email
2. Keep the password unchanged
3. Query users with the normalized email
4. Return a generic authentication error if the email is not found
5. Use `check_password_hash(user["password_hash"], password)` to verify the password
6. Return the same generic error if the password is incorrect
7. Never reveal whether the email or password was individually incorrect

Use parameterized SQL:

```sql
SELECT id, name, email, password_hash
FROM users
WHERE lower(email) = ?
```

Pass submitted email back to `login.html` on failure when the template supports a value, but do not prefill the password.

---

## 6. Files to Change

- `app.py`
  - Import `session`
  - Import `check_password_hash`
  - Configure `app.secret_key`
  - Update `login()` to handle GET and POST
  - Replace the logout placeholder with working session clearing
- `templates/login.html`
  - Submit through `url_for("login")`
  - Preserve the submitted email after an authentication failure
  - Keep the existing `email` and `password` field names
  - Preserve the existing error display

---

## 7. Files to Create

- `tests/test_login_logout.py` is optional but recommended
- No new static assets or database files

---

## 8. Dependencies

No new package is required.

Use existing dependencies:

- Flask `session`, `request`, `render_template`, `redirect`, and `url_for`
- Werkzeug `check_password_hash`
- SQLite through `database/db.py`

---

## 9. Implementation Rules

- Keep database access in `app.py` consistent with `get_db()`
- Use parameterized SQL for every query
- Normalize email before lookup
- Verify passwords with Werkzeug's `check_password_hash`
- Use a session only after successful password verification
- Clear the session on logout
- Do not expose whether an email or password failed
- Leave profile and expense routes unchanged
- Do not commit authentication changes to the database

---

## 10. Expected Behavior

### Valid login

- A seeded or registered user can log in with its stored email and password
- Email matching is case-insensitive
- The response redirects to `/profile`
- The session contains `user_id` and `user_name`

### Invalid login

- Unknown email returns HTTP 200 with the login page and generic error
- Incorrect password returns HTTP 200 with the login page and generic error
- Invalid submissions do not create or modify a session
- Submitted email remains visible; password is not retained

### Logout

- The route clears all session values
- The response redirects to `/login`
- Following logout, no authenticated session values remain

---

## 11. Test Cases

Add focused Flask tests where the repository test setup is available.

1. `GET /login` returns status 200 and includes the login form
2. Valid login redirects to `/profile`
3. Valid login stores `user_id` and `user_name` in the session
4. Login matching an email in different capitalization succeeds
5. Unknown email shows the generic login error
6. Incorrect password shows the same generic login error
7. Invalid login does not create a session
8. Failed login preserves the submitted email but not the password
9. `GET /logout` clears the session and redirects to `/login`
10. Logout leaves no session authentication values

---

## 12. Definition of Done

- [ ] `GET /login` continues to render correctly
- [ ] `POST /login` normalizes and validates submitted credentials
- [ ] Existing and newly registered users can log in
- [ ] Password verification uses `check_password_hash`
- [ ] Successful login creates `user_id` and `user_name` session values
- [ ] Successful login redirects to `/profile`
- [ ] Invalid login attempts show one generic error
- [ ] Invalid login attempts do not create a session
- [ ] Submitted email is preserved after login errors
- [ ] Logout clears the session and redirects to `/login`
- [ ] No password or password hash is stored in the session
- [ ] Existing profile and expense placeholders remain unchanged
