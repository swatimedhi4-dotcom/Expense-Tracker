# Implementation Plan: Profile Date Filter

## 1. Target Files

Files expected to change:

- `app.py`
- `templates/profile.html`
- `static/css/style.css`

Files that may gain focused coverage:

- `tests/test_profile.py`
- A dedicated date-filter test module, if the repository test structure favors
  one

No database schema or migration changes are required.

## 2. Route Update

Update `profile()` in `app.py`:

1. Preserve the existing authentication and stale-user-session checks.
2. Read `from_date` and `to_date` from `request.args` and trim both values.
3. Use `datetime.strptime(..., "%Y-%m-%d")` to validate every non-blank bound.
4. Compare parsed dates to reject a from-date after the to-date.
5. On validation failure:
   - Set a clear filter `error`.
   - Preserve both submitted values.
   - Use the existing unfiltered recent-expense query.
6. On valid input:
   - Build a parameterized recent-expense query for zero, one, or two bounds.
   - Include `user_id` in every query.
   - Keep `ORDER BY date DESC, id DESC LIMIT 5`.

Do not pass filtered values into `get_expense_summary()` or any other summary
query. Monthly totals, all-time totals, and transaction count must remain
unchanged.

## 3. Query Structure

Keep the existing unfiltered query unchanged for:

- No query parameters
- Blank bounds
- Invalid or reversed date input

For valid bounded input, build only fixed SQL clauses:

- Both bounds: `AND date >= ? AND date <= ?`
- From bound only: `AND date >= ?`
- To bound only: `AND date <= ?`

Pass only bound values as SQL parameters. Never interpolate date values into
SQL strings.

## 4. Template Update

Update `templates/profile.html`:

1. Add a GET filter form above the recent-expenses table.
2. Use `url_for("profile")` as the form action.
3. Add `from_date` and `to_date` date inputs with submitted values.
4. Add a submit action and a reset link to `/profile`.
5. Render the filter error near the controls.
6. Preserve the existing five-record table, `No description` text, and empty
   state.
7. Keep account details and summary cards unchanged.

Use template variables already passed by the route:

- `from_date`
- `to_date`
- `filter_error`

If a shared `error` variable is preferred, preserve consistency with existing
Flask templates, but do not introduce application-wide behavior changes.

## 5. Styling Update

Update `static/css/style.css` with small profile-only additions:

- Filter form and control layout
- Date input styling
- Submit/reset action styling
- Filter error styling
- Narrow-screen wrapping

Reuse existing profile, border, accent, and radius conventions. Avoid scripts
and unrelated responsive changes.

## 6. Focused Tests

Add or update profile pytest coverage for the specification:

1. Authentication redirects with and without date parameters.
2. Unfiltered behavior remains newest-first and limited to five records.
3. Both bounds return only matching owned expenses, inclusive of boundaries.
4. Single from/to bounds work independently.
5. Another user's expenses remain excluded.
6. Malformed, impossible, and reversed ranges return HTTP 200 with an error.
7. Invalid submissions preserve values and apply no filter.
8. Valid filters leave summary totals and transaction count unchanged.
9. Empty filtered results render the existing empty state.
10. Reset control returns to unfiltered `/profile`.

Keep test setup isolated and clean test-created data after each test.

## 7. Verification

Run focused checks first:

```powershell
py -m pytest -q tests/test_profile.py
```

Then run the full suite:

```powershell
py -m pytest -q
```

During manual verification:

- Check `/profile` without parameters.
- Check both date bounds.
- Check a from-only and to-only range.
- Submit malformed, impossible, and reversed dates.
- Confirm another user's expenses are absent.
- Confirm summary cards do not change.
- Check desktop and narrow-screen layouts.

## 8. Implementation Sequence

1. Add route validation and parameterized filtered query logic.
2. Pass filter values and errors to `templates/profile.html`.
3. Add filter controls to the template.
4. Add profile-only CSS.
5. Add focused pytest coverage.
6. Run focused tests and then the full suite.
7. Perform manual profile-page verification.

## 9. Guardrails

- Do not change expense data or database schema.
- Do not change the existing summary-card SQL.
- Do not filter account details or summary totals.
- Do not concatenate submitted dates into SQL.
- Do not expose cross-user expense records.
- Do not alter login, logout, registration, or expense mutation behavior.
