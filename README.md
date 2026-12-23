# Python-Based Blog Website

A responsive blogging platform built with **Python, Flask, SQLite, HTML, CSS, Bootstrap 5 and JavaScript**.

## Features
- Public homepage showing published stories.
- Search published posts by title, content, and tags.
- User registration, login, logout and personal dashboard.
- Create, edit, publish, save as draft and delete own blog posts.
- Ownership checks so users cannot edit another user's posts.
- AI-assisted title and tag suggestions with built-in fallback suggestions.
- Password hashing, CSRF protection, server-side validation and secure session cookie settings.
- Responsive editorial-style UI with reusable Jinja templates.

## Technology
- Backend: Python 3, Flask
- Database: SQLite with Flask-SQLAlchemy
- Authentication: Flask-Login and Werkzeug password hashing
- Forms/security: Flask-WTF CSRF protection
- Frontend: HTML5, CSS3, Bootstrap 5, JavaScript
- AI integration: optional OpenAI-compatible Chat Completions endpoint

## Run locally
1. Install Python 3.10 or newer.
2. Clone this repository and open its folder.
3. Create a virtual environment: `python -m venv .venv`
4. Activate it:
   - Windows: `.venv\\Scripts\\activate`
   - macOS/Linux: `source .venv/bin/activate`
5. Install dependencies: `pip install -r requirements.txt`
6. Copy `.env.example` to `.env` and set a strong `SECRET_KEY`.
7. Start the app: `python app.py`
8. Open `http://127.0.0.1:5000`.

The SQLite database and tables are initialized when the application receives its first request.

## Optional AI setup
Set these values in your local `.env` file:
- `AI_API_URL`: full chat-completions endpoint URL
- `AI_API_KEY`: API key
- `AI_MODEL`: model identifier

The AI feature remains optional. If these settings are blank, local built-in suggestions are used. Never commit real API keys or secrets.

## Run tests
`pytest`

## Deployment
A Gunicorn Procfile is included. Configure a persistent secret key, HTTPS, environment variables and persistent storage for the SQLite database. Back up the database regularly. For multi-instance deployment, use a production database server instead of a local SQLite file.

## FYP note
This is an implementation baseline for the approved Software Requirements Specification. Verify every functional and non-functional requirement against the final SRS, complete testing on the target environment, and document any approved changes before submission.
