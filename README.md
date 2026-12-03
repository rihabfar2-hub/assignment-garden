
Assignment Garden is a small Flask + SQLite productivity app that turns coursework into a garden. Each assignment is a plant; completing its tasks helps it grow, awards points, and unlocks achievement badges.

## Features

- Create assignments with a module, grade weighting, deadline, and task checklist.
- Add, complete, and delete tasks; delete assignments and their tasks.
- Track completion percentage, deadlines, overdue work, points, levels, and ranks.
- Search assignments and filter by growing, bloomed, or overdue status.
- View weekly task completions and milestone achievements.
- Persist all assignment and task data in SQLite.
- Responsive layout with light/dark system theme support.

## Requirements

- Python 3.10+
- Dependencies in `requirements.txt`

## Run locally

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
# Windows:
.venv\\Scripts\\activate
# macOS / Linux:
source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Start the application
python app.py
```

Open http://127.0.0.1:5000 in your browser. The SQLite database (`quest.db`) is created beside `database.py` on first launch. A few example assignments are added only when the database is empty. Delete `quest.db` to reset the local demo data.

For deployment, set a strong `SECRET_KEY` environment variable and run behind a production WSGI server. Do not enable Flask debug mode on a public server.

## Deploy with Docker on EC2

Build the image on the EC2 instance (with Docker installed) from the project directory:

```bash
docker build -t assignment-garden .
```

Create a secret-key file once and keep it private; reuse it when replacing the container:

```bash
umask 077
printf 'SECRET_KEY=%s\n' "$(openssl rand -hex 32)" > .env
docker volume create assignment-garden-data
docker run -d \
  --name assignment-garden \
  --restart unless-stopped \
  -p 8000:8000 \
  --env-file .env \
  -v assignment-garden-data:/data \
  assignment-garden
```

Allow inbound TCP port 8000 in the EC2 security group, then visit `http://<EC2-PUBLIC-IP>:8000`. The app runs under Gunicorn as a non-root user. Its SQLite database is stored at `/data/quest.db`; the named volume preserves it when the container is replaced. Keep both `.env` and the Docker volume when replacing the container. For a public production deployment, put the container behind HTTPS using a reverse proxy or load balancer.

## Run tests

```bash
pytest -q
```

The test suite covers the pure game rules, database persistence/migration, and key Flask routes.

## Project structure

```text
assignment_garden/
├── app.py                  # Flask routes, validation, and dashboard assembly
├── database.py             # SQLite schema and persistence functions
├── game_logic.py           # Pure points, levels, progress, and achievement rules
├── requirements.txt
├── templates/
│   └── index.html          # Responsive HTML/CSS user interface
├── tests/
│   ├── test_app.py          # Flask route tests
│   └── test_game_logic.py   # Game rules and database tests
└── README.md
```

## Design principles used

- **DRY (Don't Repeat Yourself):** game rules are centralised in `game_logic.py`; database operations are centralised in `database.py`.
- **Orthogonality:** the game rules do not depend on Flask or SQLite, so they can be tested independently.
- **Reversibility:** SQLite is isolated behind database functions, making it possible to replace the storage layer without rewriting the interface or game rules.
- **KIS (Keep It Simple):** the app uses a small Flask application, one SQLite database, server-rendered templates, and straightforward functions rather than unnecessary services.

## How the modules connect

1. The browser sends a request to a route in `app.py`.
2. `app.py` validates input and calls functions in `database.py` to read or change saved data.
3. `game_logic.py` calculates progress, points, levels, ranks, and achievements from the returned data.
4. `app.py` passes the results to `templates/index.html`, which renders the page.
5. SQLite stores assignments and tasks between application restarts.

## Live change-fix practice

A simple feature to add during the code-defence is a new achievement milestone. Add a tuple to the `milestones` list in `game_logic.py`, then add a test in `tests/test_game_logic.py`. For example, an achievement for completing five tasks could use `completed >= 5`. Explain that the business rule lives in one function, while the test verifies the condition.

Another suitable change is adding a new filter in `dashboard_data()` in `app.py`, with a matching option in the HTML form.

