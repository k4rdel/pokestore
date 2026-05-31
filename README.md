![image](app/static/logo.png)
A minimal, production-ready Flask application for browsing, searching and managing a Pokemon card collection.

## Table of Contents
- [Overview](#overview)
- [Features](#features)
- [Tech Stack](#tech-stack)
- [Quick Start](#quick-start)
- [Database & Migrations](#database--migrations)
- [Internationalization](#internationalization)
- [Project Structure](#project-structure)

## Overview

PokeStore is a Flask-based web application that provides a clean interface for viewing Pokemon card sets and individual cards, searching the card catalog, and managing a personal collection. It is designed to be extensible and suitable as a small production prototype.

## Features

- Browse card sets and cards with pagination
- Full-text search on cards
- Card detail pages with counts and links to collections
- User account pages (login/register forms present)
- Multi-language support (translations available)
- Database migrations using Alembic

## Tech Stack

- Python 3.11+ (project built in a virtualenv)
- Flask (web framework)
- SQLAlchemy (ORM)
- Alembic (migrations)
- Jinja2 (templating)
- Bootstrap / CSS for layout (static files)

## Quick Start

Follow these steps to run the app locally.

1. Create and activate a Python virtual environment

```bash
python -m venv venv
source venv/bin/activate
```

2. Install dependencies

```bash
pip install -r requirements.txt
```

3. Create or configure the instance folder and environment variables

```bash
cp instance/config.example.py instance/config.py
# Edit instance/config.py to set SECRET_KEY and DATABASE_URI
```

4. Initialize the database and run migrations

```bash
flask db upgrade
```

5. Run the development server

```bash
python app.py
# then open http://127.0.0.1:5000
```

Notes:
- Use a production WSGI server (Gunicorn / uWSGI) for deployment.
- If you use a different Python executable, adjust the commands accordingly.

## Database & Migrations

This project uses SQLAlchemy + Alembic for migrations. Migration scripts live in the `migrations/` directory.

Common commands:

```bash
flask db revision -m "message"
flask db upgrade
flask db downgrade -1
```

## Internationalization

The app includes translations under `app/translations/`. The project uses Babel for message extraction. To extract and update translations:

```bash
pybabel extract -F babel.cfg -o messages.pot app
pybabel update -i messages.pot -d app/translations
pybabel compile -d app/translations
```

## Project Structure

High-level layout:

- `app/` — application package
  - `routes.py` — Flask routes and view logic
  - `models.py` — SQLAlchemy models
  - `forms.py` — WTForms definitions
  - `templates/` — Jinja2 templates
  - `static/` — CSS, images, and JS
- `migrations/` — Alembic migrations
- `instance/` — instance-specific config (not tracked)
- `app.py` — app entrypoint
