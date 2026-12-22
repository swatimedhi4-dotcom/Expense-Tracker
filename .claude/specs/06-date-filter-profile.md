# Spec Document

## 1. Overview

Add an optional date-range filter to the authenticated Spendly profile page.

The filter controls which expenses appear in the **Recent expenses** section.
It does not change:

- This month total
- All-time total
- Transaction count
- Account details
- Expense data owned by another user

This specification depends on the database, authentication, and profile
implementations in `.claude/specs/01-database.md`,
`.claude/specs/03-login-and-logout.md`, and
`.claude/specs/04-profile-page.md`.

---

## 2. Route and Query Parameters

Update `profile()` in `app.py` so `/profile` accepts optional query parameters:

- `from_date`
- `to_date`

Keep the route as `GET /profile`.

Examples:

- `/profile`
- `/profile?from_date=2026-01-01`
- `/profile?to_date=2026-01-31`
- `/profile?from_date=2026-01-01&to_date=2026-01-31`

Request values must be read with `request.args.get("...", "")`.

---

## 3. Authentication and Ownership

Unauthenticated requests must continue to redirect to `url_for("login")`.

If the session's user no longer exists:

1. Clear the stale session.
2. Redirect to `url_for("login")`.

Every filtered expense query must include the authenticated `user_id`.
Never expose or return another user's expenses.

No expense data may be mutated by this feature.

---

## 4. Date Input Rules

Trim `from_date` and `to_date` before validation.

An omitted or blank date bound is allowed:

- Blank `from_date` means no lower date limit.
- Blank `to_date` means no upper date limit.
- Both blank means no date filter.

Every non-blank date must be:

- In strict `YYYY-MM-DD` format.
- A real calendar date.

Use `datetime.strptime(value, "%Y-%m-%d")` and require that formatted output
equals the submitted value.

If either date is invalid:

- Render `/profile` with HTTP 200.
- Show a clear `error` value in the filter area.
- Preserve the submitted values in the form.
- Apply no date filter to the recent-expense list.

If `from_date` is later than `to_date`:

- Render `/profile` with HTTP 200.
- Show a clear `error` value.
- Preserve both submitted values.
- Apply no date filter.

Examples of invalid dates include `2026-2-01`, `2026-02-30`, and `abc`.

---

## 5. Expense Filtering

When the filter is valid and at least one bound is present, the recent-expense
query must include only expenses satisfying the submitted range.

The expense date is stored as `YYYY-MM-DD`, so string comparisons may be used
after strict date validation.

Use parameterized SQL:

```sql
SELECT date, category, description, amount
FROM expenses
WHERE user_id = ?
  AND date >= ?
  AND date <= ?
ORDER BY date DESC, id DESC
LIMIT 5
```

Adapt the query only as needed for an omitted lower or upper bound. Add the
corresponding bound without SQL string concatenation of submitted values.
Parameterize every bound.

The recent-expense section must still return at most five records and must
remain ordered newest first.

The filter must not alter:

- `monthly_total`
- `total_spent`
- `expense_count`
- Summary-card values

---

## 6. Template Requirements

Update `templates/profile.html` using Jinja inheritance from `base.html`.

Add a filter form inside or immediately above the recent-expense card.

The form must:

- Use `GET`
- Submit to `url_for("profile")`
- Include a `from_date` date input
- Include a `to_date` date input
- Preserve submitted values after validation failure
- Include an accessible submit button
- Include a clear/reset link or button that navigates to `/profile`
- Display `error` near the filter controls

The recent-expense heading should remain "Recent expenses".

When the filter is valid but no expenses match:

- Continue rendering the existing empty state:
  - `No expenses yet`
  - `Start tracking your spending to see it here`

When no filter is selected, preserve the existing unfiltered recent-expense
behavior.

Keep the profile page responsive and consistent with existing CSS patterns.

---

## 7. Styling

Update `static/css/style.css` only as needed for profile date-filter controls.

Existing profile styles must remain intact. Add styles for:

- Filter form layout
- Date inputs
- Filter action buttons
- Filter error text
- Narrow-screen wrapping

Do not add charts, pagination, category filters, or JavaScript dependencies.

---

## 8. Test Cases

Create focused pytest tests under `tests/` using isolated users and expenses
and clean test data after each test.

### Authentication

1. Anonymous `GET /profile` redirects to `/login`.
2. Anonymous `GET /profile?from_date=...&to_date=...` redirects to `/login`.

### Unfiltered behavior

3. `/profile` retains the existing newest-first, five-record limit.

### Both bounds

4. Valid from and to dates show only matching owned expenses.
5. Expenses outside the inclusive range are excluded.
6. Another user's matching expenses are excluded.
7. The range is inclusive of both boundary dates.

### One bound

8. `from_date` alone includes expenses on or after the bound.
9. `to_date` alone includes expenses on or before the bound.

### Validation

10. A malformed date returns HTTP 200 with a clear error and no filter applied.
11. An impossible calendar date returns HTTP 200 with a clear error.
12. `from_date` later than `to_date` returns HTTP 200 with a clear error.
13. Invalid submissions preserve both submitted values.
14. Invalid submissions do not change summary totals or result in an expense leak.

### Reset and empty state

15. The filter includes a reset link that returns to unfiltered `/profile`.
16. A valid range with no matches shows the existing empty state.

### Summary stability

17. A valid filter does not change monthly, all-time, or transaction-count cards.

---

## 9. Definition of Done

- [ ] `/profile` accepts optional `from_date` and `to_date` query parameters.
- [ ] Date inputs are strict and trimmed.
- [ ] Invalid or reversed ranges return HTTP 200 with an error and no filter.
- [ ] Both date bounds are inclusive.
- [ ] A missing bound is treated as unbounded.
- [ ] Filtering is limited to the recent-expense list.
- [ ] Summary cards remain unchanged by filtering.
- [ ] The query includes `user_id` and parameterized date values.
- [ ] Another user's expenses are never visible.
- [ ] The filtered list remains ordered newest first and limited to five records.
- [ ] Submitted values are preserved after validation errors.
- [ ] A reset/control exists to return to unfiltered profile behavior.
- [ ] Existing profile behavior passes focused and full pytest suites.
