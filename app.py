import os, re, secrets
from datetime import datetime
from flask import Flask, request, redirect, url_for, flash, jsonify, render_template, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
import requests

load_dotenv()
app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.getenv("SECRET_KEY") or secrets.token_hex(32),
    SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL", "sqlite:///blog.db"),
    SQLALCHEMY_TRACK_MODIFICATIONS=False,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
)
db = SQLAlchemy(app)
csrf = CSRFProtect(app)
login_manager = LoginManager(app)
login_manager.login_view = "login_view"
login_manager.login_message = "Please log in to access that page."

@app.context_processor
def inject_globals():
    return {"current_year": datetime.now().year}

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(40), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    posts = db.relationship("Post", backref="author", cascade="all, delete-orphan", lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    content = db.Column(db.Text, nullable=False)
    tags = db.Column(db.String(300), default="")
    is_published = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)

@login_manager.user_loader
def load_user(user_id):
    try:
        return db.session.get(User, int(user_id))
    except (TypeError, ValueError):
        return None

def owned_post(post_id):
    post = db.session.get(Post, post_id)
    if post is None or post.user_id != current_user.id:
        abort(404)
    return post

@app.route("/")
def home():
    q = request.args.get("q", "").strip()[:100]
    query = Post.query.filter_by(is_published=True)
    if q:
        term = f"%{q}%"
        query = query.filter(db.or_(Post.title.ilike(term), Post.content.ilike(term), Post.tags.ilike(term)))
    posts = query.order_by(Post.created_at.desc()).all()
    return render_template("home.html", posts=posts, q=q)

@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not re.fullmatch(r"[A-Za-z0-9_]{3,40}", username):
            flash("Username must be 3–40 letters, numbers, or underscores.", "danger")
        elif not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            flash("Enter a valid email address.", "danger")
        elif len(password) < 8:
            flash("Password must contain at least 8 characters.", "danger")
        elif User.query.filter(db.or_(User.username == username, User.email == email)).first():
            flash("That username or email is already registered.", "danger")
        else:
            user = User(username=username, email=email)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash("Your account is ready. Welcome!", "success")
            return redirect(url_for("dashboard"))
    return render_template("auth.html", mode="register", heading="Create account",
                           eyebrow="YOUR SPACE TO WRITE", intro="Join a community built around stories and ideas.")

@app.route("/login", methods=["GET", "POST"])
def login_view():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        identity = request.form.get("identity", "").strip()
        user = User.query.filter(db.or_(User.username == identity, User.email == identity.lower())).first()
        if user and user.check_password(request.form.get("password", "")):
            login_user(user, remember=request.form.get("remember") == "on")
            flash("Welcome back!", "success")
            return redirect(request.args.get("next") or url_for("dashboard"))
        flash("Invalid username/email or password.", "danger")
    return render_template("auth.html", mode="login", heading="Welcome back",
                           eyebrow="GOOD TO SEE YOU AGAIN", intro="Log in to continue your writing journey.")

@app.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("home"))

@app.route("/dashboard")
@login_required
def dashboard():
    posts = Post.query.filter_by(user_id=current_user.id).order_by(Post.updated_at.desc()).all()
    return render_template("dashboard.html", posts=posts)

@app.route("/post/new", methods=["GET", "POST"])
@login_required
def new_post():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()
        if not title or not content:
            flash("Title and story content are required.", "danger")
        elif len(title) > 180:
            flash("Title must be 180 characters or fewer.", "danger")
        else:
            post = Post(title=title, content=content, tags=request.form.get("tags", "").strip()[:300],
                        is_published=request.form.get("is_published") == "on", author=current_user)
            db.session.add(post)
            db.session.commit()
            flash("Your story has been saved.", "success")
            return redirect(url_for("dashboard"))
    return render_template("editor.html", heading="Write a new story", post=None)

@app.route("/post/<int:post_id>")
def view_post(post_id):
    post = db.session.get(Post, post_id)
    if post is None or (not post.is_published and
                        (not current_user.is_authenticated or current_user.id != post.user_id)):
        abort(404)
    return render_template("post.html", post=post)

@app.route("/post/<int:post_id>/edit", methods=["GET", "POST"])
@login_required
def edit_post(post_id):
    post = owned_post(post_id)
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()
        if not title or not content:
            flash("Title and story content are required.", "danger")
        elif len(title) > 180:
            flash("Title must be 180 characters or fewer.", "danger")
        else:
            post.title = title
            post.content = content
            post.tags = request.form.get("tags", "").strip()[:300]
            post.is_published = request.form.get("is_published") == "on"
            db.session.commit()
            flash("Your changes have been saved.", "success")
            return redirect(url_for("dashboard"))
    return render_template("editor.html", heading="Edit your story", post=post)

@app.route("/post/<int:post_id>/delete", methods=["POST"])
@login_required
def delete_post(post_id):
    post = owned_post(post_id)
    db.session.delete(post)
    db.session.commit()
    flash("Your post has been deleted.", "info")
    return redirect(url_for("dashboard"))

def get_ai_response(prompt):
    api_url = os.getenv("AI_API_URL", "").strip()
    api_key = os.getenv("AI_API_KEY", "").strip()
    model = os.getenv("AI_MODEL", "").strip()
    if not all((api_url, api_key, model)):
        return None
    response = requests.post(
        api_url,
        headers={"Authorization": f"Bearer {api_key}"},
        json={"model": model, "messages": [
            {"role": "system", "content": "You are a concise blog writing assistant. Return only the requested suggestions."},
            {"role": "user", "content": prompt}], "temperature": 0.7},
        timeout=25,
    )
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"].strip()

@app.route("/api/ai/titles", methods=["POST"])
@login_required
def generate_titles():
    topic = str((request.get_json(silent=True) or {}).get("topic", "")).strip()[:500]
    if len(topic) < 3:
        return jsonify(error="Write a title or some story content first."), 400
    try:
        result = get_ai_response("Suggest 5 engaging blog titles, one per line, without numbering. Topic: " + topic)
        if result:
            suggestions = [line.strip(" -*0123456789.\t") for line in result.splitlines() if line.strip()][:5]
            return jsonify(suggestions=suggestions, source="ai")
    except (requests.RequestException, KeyError, ValueError):
        app.logger.exception("AI title generation failed")
        return jsonify(error="The AI service is unavailable. Check your AI configuration."), 502
    words = re.findall(r"[A-Za-z0-9']+", topic)
    phrase = " ".join(words[:9]).title() or "Your Next Story"
    return jsonify(source="built-in", suggestions=[
        f"The Story Behind {phrase}", f"What You Should Know About {phrase}",
        f"A Beginner's Guide to {phrase}", f"Lessons Learned from {phrase}",
        f"Exploring {phrase}"])

@app.route("/api/ai/tags", methods=["POST"])
@login_required
def generate_tags():
    content = str((request.get_json(silent=True) or {}).get("content", "")).strip()[:5000]
    if len(content) < 20:
        return jsonify(error="Write at least 20 characters before generating tags."), 400
    try:
        result = get_ai_response("Suggest 5 to 8 relevant short blog tags, comma-separated only. Content: " + content)
        if result:
            tags = [item.strip().lstrip("#") for item in re.split(r"[,\n]", result) if item.strip()][:8]
            return jsonify(tags=tags, source="ai")
    except (requests.RequestException, KeyError, ValueError):
        app.logger.exception("AI tag generation failed")
        return jsonify(error="The AI service is unavailable. Check your AI configuration."), 502
    stop_words = {"this","that","with","from","have","your","about","there","their","will","would","could","should","into","when","what","where","which","while","been","were","they","them","then","than","also","very","just","more","some","such","only","over","under","each","because","through","after","before","these","those","blog"}
    counts = {}
    for word in re.findall(r"[a-zA-Z]{4,}", content.lower()):
        if word not in stop_words:
            counts[word] = counts.get(word, 0) + 1
    return jsonify(tags=[word for word, _ in sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:8]], source="built-in")

@app.errorhandler(404)
def not_found(error):
    return render_template("404.html"), 404

@app.before_request
def ensure_database_tables():
    if not app.extensions.get("blog_database_ready"):
        db.create_all()
        app.extensions["blog_database_ready"] = True

if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "false").lower() == "true")
