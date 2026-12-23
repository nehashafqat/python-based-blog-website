import pytest
from app import app, db, User, Post

@pytest.fixture()
def client():
    app.config.update(TESTING=True, WTF_CSRF_ENABLED=False, SQLALCHEMY_DATABASE_URI="sqlite://")
    with app.app_context():
        db.drop_all()
        db.create_all()
        yield app.test_client()
        db.session.remove()
        db.drop_all()

def register(client, username="testuser", email="test@example.com", password="password123"):
    return client.post("/register", data={"username": username, "email": email, "password": password}, follow_redirects=True)

def test_home_page_loads(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Every great idea" in response.data

def test_user_can_register_and_open_dashboard(client):
    response = register(client)
    assert response.status_code == 200
    assert b"My posts" in response.data

def test_duplicate_registration_is_rejected(client):
    register(client)
    response = client.post("/register", data={"username": "testuser", "email": "test@example.com", "password": "password123"}, follow_redirects=True)
    assert b"already registered" in response.data

def test_user_can_create_and_view_post(client):
    register(client)
    response = client.post("/post/new", data={"title": "My first story", "content": "A little story about learning Flask.", "tags": "python, flask", "is_published": "on"}, follow_redirects=True)
    assert response.status_code == 200
    assert b"My first story" in response.data
    with app.app_context():
        post = Post.query.filter_by(title="My first story").first()
        assert post is not None
        post_id = post.id
    response = client.get(f"/post/{post_id}")
    assert response.status_code == 200
    assert b"A little story about learning Flask." in response.data

def test_draft_is_not_public(client):
    register(client)
    client.post("/post/new", data={"title": "Private draft", "content": "This is not published.",}, follow_redirects=True)
    with app.app_context():
        post = Post.query.filter_by(title="Private draft").first()
        post_id = post.id
    assert client.get(f"/post/{post_id}").status_code == 404
    assert b"Private draft" not in client.get("/").data

def test_user_cannot_edit_another_users_post(client):
    register(client, "writerone", "one@example.com")
    client.post("/post/new", data={"title": "Owned story", "content": "Owner only.", "is_published": "on"})
    with app.app_context():
        post_id = Post.query.filter_by(title="Owned story").first().id
    client.post("/logout")
    register(client, "writertwo", "two@example.com")
    assert client.get(f"/post/{post_id}/edit").status_code == 404
