# Python-Based Blog Website

A Flask + SQLite blogging platform implementing the approved FYP scope.

## Features
- Visitor access to published posts and public search.
- User registration, login, and logout.
- Authenticated users can create, publish, save drafts, edit, and delete their own posts.
- Search published posts by title, content, or tags.
- AI-assisted title and tag suggestions; built-in local suggestions work without an API key.
- Password hashing, ownership checks, CSRF protection, and server-side validation.

## Stack
Python, Flask, Flask-SQLAlchemy, Flask-Login, Flask-WTF, SQLite, HTML, CSS, Bootstrap 5.

## Run locally
1. Install Python 3.10+.
2. Create and activate a virtual environment.
3. Run `pip install -r requirements.txt`.
4. Copy `.env.example` to `.env` and set a strong random `SECRET_KEY`.
5. Run `python app.py`.
6. Visit http://127.0.0.1:5000.

The SQLite database is created automatically on first run.

## Optional AI provider
Set `AI_API_URL`, `AI_API_KEY`, and `AI_MODEL` in your local `.env` for an OpenAI-compatible Chat Completions endpoint. Never commit API keys. With these unset, the built-in suggestion fallback is used.

## Deployment
Use a production WSGI server such as Gunicorn, configure HTTPS and a strong secret key, and back up the SQLite database regularly. This first implementation must be tested against the complete SRS before final submission.
