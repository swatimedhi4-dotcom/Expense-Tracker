# Copilot Instructions

## Project shape

Spendly is a small Flask expense-tracker application. The repository is in a
student implementation stage: several routes and the database integration are
still placeholders.

- `app.py` creates the Flask application and is the central route registry.
- `database/db.py` is a scaffold for SQLite setup; it currently does not
  implement `get_db()`, `init_db()`, or `seed_db()`.
- `templates/` contains Jinja pages. `base.html` is the shared layout, and
  feature pages extend it.
- `static/css/style.css` contains the complete visual stylesheet.
- `static/js/main.js` contains the landing-page video modal behavior.
- `requirements.txt` defines Flask, Werkzeug, pytest, and pytest-flask.

The landing page and public/auth shell are implemented. `login` and `register`
currently render GET pages only and contain POST forms without backend handlers.
The logout, profile, and expense mutation routes in `app.py` are placeholders
and must not be treated as implemented functionality.

## Setup and commands

Create and activate a virtual environment before installing dependencies:

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Start the development server from the repository root:

```powershell
python app.py
```

The app listens on `http://127.0.0.1:5001/` and enables Flask debug mode.

There is currently no test suite and no lint or build command in the repository.
After tests are added, run the full pytest suite with:

```powershell
python -m pytest -q
```

Run one test module or one test function with pytest node IDs:

```powershell
python -m pytest -q tests/test_app.py
python -m pytest -q tests/test_app.py::test_landing_page
```

Use `python -m pytest --collect-only -q` to verify test discovery.

## Database conventions

`expense_tracker.db` is the intended SQLite database name and is already ignored
by Git. Implement database support in `database/db.py`, preserving these intended
contracts:

- `get_db()` returns a connection with a SQLite `row_factory` and foreign key
  enforcement enabled.
- `init_db()` creates schema with `CREATE TABLE IF NOT EXISTS`.
- `seed_db()` inserts development-only sample data.

Keep database access in the Flask application consistent with the selected
connection and initialization helpers rather than opening ad hoc connections in
individual routes.

## Flask and template conventions

- Route functions live in `app.py`; endpoint names match the function names
  (for example, `landing`, `login`, and `terms`).
- Use `render_template()` for HTML responses and `url_for()` for Flask routes
  and static assets in templates.
- Add new pages through Jinja inheritance from `base.html` using `title`,
  `content`, `head`, and `scripts` blocks as appropriate.
- Preserve the existing form field names in `register.html` and `login.html`
  (`name`, `email`, `password`) when implementing authentication.
- The authentication templates already support an `error` template variable;
  pass an error value to `render_template()` when authentication fails.
- New static assets should follow `static/css/` and `static/js/`; reference
  them through `url_for('static', filename='...')`.

## Frontend conventions

- The base layout owns the navbar, footer, shared Google Fonts imports,
  stylesheet link, and global script include.
- Use existing block structure rather than duplicating the shared document
  shell in individual templates.
- `main.js` owns landing-page modal behavior and expects the optional
  `SPENDLY_YOUTUBE_VIDEO_ID` constant to remain the central video configuration.
- The interface uses the rupee symbol and personal-finance labels; retain this
  domain and visual language in expense features.
- CSS is organized as a single stylesheet in `static/css/style.css`; changes
  should preserve the existing responsive and component-style patterns.
