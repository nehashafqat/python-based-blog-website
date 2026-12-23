import os, re, secrets
from datetime import datetime
from flask import Flask, request, redirect, url_for, flash, jsonify, render_template_string, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
import requests

load_dotenv()
app=Flask(__name__)
app.config.update(SECRET_KEY=os.getenv("SECRET_KEY") or secrets.token_hex(32),
 SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL","sqlite:///blog.db"),
 SQLALCHEMY_TRACK_MODIFICATIONS=False, SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")
db=SQLAlchemy(app); csrf=CSRFProtect(app); login=LoginManager(app); login.login_view="login"

class User(UserMixin,db.Model):
 id=db.Column(db.Integer,primary_key=True); username=db.Column(db.String(40),unique=True,nullable=False)
 email=db.Column(db.String(120),unique=True,nullable=False); password_hash=db.Column(db.String(255),nullable=False)
 created_at=db.Column(db.DateTime,default=datetime.utcnow)
 posts=db.relationship("Post",backref="author",cascade="all, delete-orphan",lazy=True)
 def set_password(self,p): self.password_hash=generate_password_hash(p)
 def check_password(self,p): return check_password_hash(self.password_hash,p)
class Post(db.Model):
 id=db.Column(db.Integer,primary_key=True); title=db.Column(db.String(180),nullable=False)
 content=db.Column(db.Text,nullable=False); tags=db.Column(db.String(300),default="")
 is_published=db.Column(db.Boolean,default=True,nullable=False); created_at=db.Column(db.DateTime,default=datetime.utcnow)
 updated_at=db.Column(db.DateTime,default=datetime.utcnow,onupdate=datetime.utcnow)
 user_id=db.Column(db.Integer,db.ForeignKey("user.id"),nullable=False)
@login.user_loader
def load_user(uid): return db.session.get(User,int(uid))

BASE="""<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>{{ title }} · Ink & Ideas</title><link href=https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css rel=stylesheet><link href=https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&family=Playfair+Display:ital,wght@0,600;1,500&display=swap rel=stylesheet><style>
:root{--ink:#292720;--muted:#827e74;--paper:#faf9f6;--line:#e9e4da;--gold:#a98b63}body{background:var(--paper);color:var(--ink);font-family:'DM Sans',sans-serif;min-height:100vh}.navbar{border-bottom:1px solid var(--line);background:#faf9f6}.navbar-brand{font-weight:700}.brand{color:var(--gold)}.wrap{max-width:1060px}.hero{background:#f0ece3;padding:75px 8%;border-radius:0 0 25px 25px}.hero h1{font:600 clamp(2.8rem,7vw,4.7rem)/1.05 'Playfair Display',serif;letter-spacing:-2px}.hero em{color:var(--gold)}.eyebrow{font-size:.68rem;letter-spacing:3px;color:var(--gold);font-weight:700}.card-post,.panel{border:1px solid var(--line);border-radius:14px;background:white;padding:25px;height:100%}.card-post h3{font:600 1.45rem 'Playfair Display',serif}.card-post a{color:var(--ink);text-decoration:none}.muted{color:var(--muted);font-size:.86rem}.form-control{border-color:var(--line);padding:11px}.form-control:focus{border-color:var(--gold);box-shadow:0 0 0 .2rem #a98b6322}.btn-dark{background:#292720;border-color:#292720}.tag{background:#f0ece3;color:#806b4e;padding:4px 9px;border-radius:20px;font-size:.72rem;margin:3px;display:inline-block}.content{white-space:pre-wrap;line-height:1.9;font-size:1.06rem}.article{max-width:760px;margin:55px auto}.article h1{font:600 clamp(2.3rem,6vw,4rem)/1.1 'Playfair Display',serif}.suggestion button{border:1px solid #d8c9b3;background:#fbf8f2;border-radius:20px;padding:6px 12px;margin:4px;font-size:.8rem}.footer{border-top:1px solid var(--line);color:var(--muted);padding:25px 0;margin-top:70px;font-size:.8rem}.table td{vertical-align:middle}.status{font-size:.75rem;color:#55734e}.status.draft{color:#987849}@media(max-width:700px){.hero{padding:50px 25px}.article{padding:0 15px}}
</style></head><body><nav class='navbar navbar-expand-lg'><div class='container wrap'><a class=navbar-brand href="{{ url_for('home') }}"><span class=brand>✦</span> Ink & Ideas</a><div class='ms-auto d-flex align-items-center gap-3'><a class=nav-link href="{{ url_for('home') }}">Explore</a>{% if current_user.is_authenticated %}<a class=nav-link href="{{ url_for('dashboard') }}">My posts</a><a class='btn btn-dark btn-sm rounded-pill px-3' href="{{ url_for('new_post') }}">＋ Write</a><form method=post action="{{ url_for('logout') }}">{{ csrf_token() }}<button class='btn btn-link nav-link'>Log out</button></form>{% else %}<a class=nav-link href="{{ url_for('login') }}">Log in</a><a class='btn btn-dark btn-sm rounded-pill' href="{{ url_for('register') }}">Join</a>{% endif %}</div></div></nav><main class='container wrap py-4'>{% with msgs=get_flashed_messages(with_categories=true) %}{% for c,m in msgs %}<div class='alert alert-{{ c }}'>{{ m }}</div>{% endfor %}{% endwith %}{{ body|safe }}</main><footer class=footer><div class='container wrap'>© {{ year }} Ink & Ideas · Write freely. Share thoughtfully.</div></footer></body></html>"""
def page(body,title="Ink & Ideas",**ctx):
 return render_template_string(BASE,body=render_template_string(body,**ctx),title=title,year=datetime.now().year)
def own(pid):
 p=db.session.get(Post,pid)
 if not p or p.user_id!=current_user.id: abort(404)
 return p

@app.route("/")
def home():
 q=request.args.get("q","").strip(); query=Post.query.filter_by(is_published=True)
 if q:
  like="%"+q+"%"; query=query.filter(db.or_(Post.title.ilike(like),Post.content.ilike(like),Post.tags.ilike(like)))
 posts=query.order_by(Post.created_at.desc()).all()
 body="""<section class=hero><span class=eyebrow>A HOME FOR YOUR IDEAS</span><h1>Every great idea<br><em>deserves a story.</em></h1><p class='muted my-3'>Discover thoughtful reads, share what you know, and turn your ideas into words.</p><a class='btn btn-dark rounded-pill px-4' href='{{ url_for("new_post") if current_user.is_authenticated else url_for("register") }}'>Start writing →</a></section><div class='d-flex justify-content-between align-items-end flex-wrap gap-3 my-5'><div><span class=eyebrow>THE READING ROOM</span><h2 class='mt-2' style=\"font:600 2rem 'Playfair Display'\">{{ 'Search results' if q else 'Fresh from the community' }}</h2></div><form class='d-flex' method=get><input class=form-control name=q value='{{ q }}' placeholder='Search stories...'><button class='btn btn-outline-dark ms-2'>Search</button></form></div>{% if posts %}<div class='row g-4'>{% for p in posts %}<div class='col-md-6 col-lg-4'><article class=card-post><span class=eyebrow>STORY · {{ p.created_at.strftime('%d %b %Y') }}</span><h3 class='mt-3'><a href='{{ url_for("view_post",pid=p.id) }}'>{{ p.title }}</a></h3><p class=muted>{{ p.content|truncate(150) }}</p><div class=muted>By {{ p.author.username }}</div>{% for t in p.tags.split(',') if t.strip() %}<span class=tag>#{{ t.strip() }}</span>{% endfor %}</article></div>{% endfor %}</div>{% else %}<div class='panel text-center py-5'><h3>No stories found yet</h3><p class=muted>Be the first to share an idea.</p></div>{% endif %}"""
 return page(body,"Discover stories",posts=posts,q=q)

@app.route("/register",methods=["GET","POST"])
def register():
 if current_user.is_authenticated:return redirect(url_for("dashboard"))
 if request.method=="POST":
  u=request.form.get("username","").strip(); e=request.form.get("email","").strip().lower(); pw=request.form.get("password","")
  if not re.fullmatch(r"[A-Za-z0-9_]{3,40}",u): flash("Username must be 3–40 letters, numbers, or underscores.","danger")
  elif not re.fullmatch(r"[^@\\s]+@[^@\\s]+\\.[^@\\s]+",e): flash("Enter a valid email address.","danger")
  elif len(pw)<8: flash("Password must be at least 8 characters.","danger")
  elif User.query.filter(db.or_(User.username==u,User.email==e)).first(): flash("Username or email already exists.","danger")
  else:
   user=User(username=u,email=e); user.set_password(pw); db.session.add(user); db.session.commit(); login_user(user); flash("Account created. Welcome!","success"); return redirect(url_for("dashboard"))
 body="""<div class='row justify-content-center py-5'><div class='col-md-6 col-lg-5 panel'><span class=eyebrow>YOUR SPACE TO WRITE</span><h1 class='my-3' style=\"font:600 2.5rem 'Playfair Display'\">Create account</h1><form method=post>{{ csrf_token() }}<label class=form-label>Username</label><input class='form-control mb-3' name=username required minlength=3 maxlength=40 pattern='[A-Za-z0-9_]+'><label class=form-label>Email</label><input class='form-control mb-3' name=email type=email required><label class=form-label>Password (8+ characters)</label><input class='form-control mb-3' name=password type=password minlength=8 required><button class='btn btn-dark rounded-pill w-100'>Create my account</button></form><p class='muted mt-3'>Already registered? <a href='{{ url_for("login") }}'>Log in</a></p></div></div>"""
 return page(body,"Create account")
@app.route("/login",methods=["GET","POST"])
def login_view():
 if current_user.is_authenticated:return redirect(url_for("dashboard"))
 if request.method=="POST":
  ident=request.form.get("identity","").strip(); u=User.query.filter(db.or_(User.username==ident,User.email==ident.lower())).first()
  if u and u.check_password(request.form.get("password","")): login_user(u,remember=bool(request.form.get("remember"))); return redirect(url_for("dashboard"))
  flash("Invalid username/email or password.","danger")
 body="""<div class='row justify-content-center py-5'><div class='col-md-6 col-lg-5 panel'><span class=eyebrow>WELCOME BACK</span><h1 class='my-3' style=\"font:600 2.5rem 'Playfair Display'\">Log in</h1><form method=post>{{ csrf_token() }}<label class=form-label>Username or email</label><input class='form-control mb-3' name=identity required><label class=form-label>Password</label><input class='form-control mb-3' name=password type=password required><label class='mb-3'><input type=checkbox name=remember> Remember me</label><button class='btn btn-dark rounded-pill w-100'>Log in</button></form><p class='muted mt-3'>New here? <a href='{{ url_for("register") }}'>Create an account</a></p></div></div>"""
 return page(body,"Log in")
@app.route("/logout",methods=["POST"])
@login_required
def logout(): logout_user(); flash("You have been logged out.","info"); return redirect(url_for("home"))
@app.route("/dashboard")
@login_required
def dashboard():
 posts=Post.query.filter_by(user_id=current_user.id).order_by(Post.updated_at.desc()).all()
 body="""<div class='py-4'><span class=eyebrow>YOUR WRITING SPACE</span><div class='d-flex justify-content-between flex-wrap gap-3'><h1 style=\"font:600 2.8rem 'Playfair Display'\">Hello, {{ current_user.username }}.</h1><a class='btn btn-dark rounded-pill h-50' href='{{ url_for("new_post") }}'>＋ New story</a></div><p class=muted>All your stories, together in one place.</p></div><div class=panel><h3 style=\"font:600 1.5rem 'Playfair Display'\">My posts ({{ posts|length }})</h3>{% if posts %}<div class=table-responsive><table class='table mt-3'><thead><tr><th>Title</th><th>Updated</th><th>Status</th><th>Actions</th></tr></thead><tbody>{% for p in posts %}<tr><td>{{ p.title }}</td><td>{{ p.updated_at.strftime('%d %b %Y') }}</td><td><span class='status {{ "draft" if not p.is_published else "" }}'>{{ "Published" if p.is_published else "Draft" }}</span></td><td><a href='{{ url_for("edit_post",pid=p.id) }}'>Edit</a> · <form class=d-inline method=post action='{{ url_for("delete_post",pid=p.id) }}' onsubmit='return confirm("Delete this post?")'>{{ csrf_token() }}<button class='btn btn-link btn-sm text-danger p-0'>Delete</button></form></td></tr>{% endfor %}</tbody></table></div>{% else %}<p class=muted>No posts yet. Create your first story.</p>{% endif %}</div>"""
 return page(body,"My dashboard",posts=posts)

EDITOR="""<div class='py-4'><span class=eyebrow>THE WRITER'S DESK</span><h1 style=\"font:600 2.7rem 'Playfair Display'\">{{ heading }}</h1><p class=muted>Shape your thoughts. Your words deserve a little space.</p></div><div class=panel><form method=post>{{ csrf_token() }}<label class=form-label>Post title</label><div class='d-flex gap-2 flex-wrap'><input id=title class=form-control name=title maxlength=180 required placeholder='Give your story a title...' value='{{ p.title if p else "" }}'><button class='btn btn-outline-secondary' type=button id=title-ai>✦ Suggest titles</button></div><div id=title-results class=suggestion></div><label class='form-label mt-4'>Your story</label><textarea id=content class=form-control name=content rows=14 required placeholder='Once upon an idea...'>{{ p.content if p else "" }}</textarea><div class='d-flex justify-content-end mt-2'><button class='btn btn-outline-secondary btn-sm' type=button id=tags-ai>✦ Generate tags</button></div><div id=tag-results class=suggestion></div><label class='form-label mt-3'>Tags (comma-separated)</label><input id=tags class=form-control name=tags maxlength=300 value='{{ p.tags if p else "" }}' placeholder='technology, learning, stories'><div class='d-flex justify-content-between flex-wrap gap-3 mt-4'><label><input type=checkbox name=is_published {% if not p or p.is_published %}checked{% endif %}> Publish this post</label><div><a class='btn btn-light rounded-pill' href='{{ url_for("dashboard") }}'>Cancel</a> <button class='btn btn-dark rounded-pill px-4'>Save post</button></div></div></form></div><script>
const csrf=document.querySelector('input[name=csrf_token]').value;
async function suggest(endpoint,payload,target,key,field){target.textContent='Generating...';try{let r=await fetch(endpoint,{method:'POST',headers:{'Content-Type':'application/json','X-CSRFToken':csrf},body:JSON.stringify(payload)});let d=await r.json();if(!r.ok)throw Error(d.error||'Could not generate suggestions');target.replaceChildren();let note=document.createElement('small');note.textContent=d.source==='ai'?'AI suggestions — click to use:':'Suggestions — click to use:';target.append(note);d[key].forEach(v=>{let b=document.createElement('button');b.type='button';b.textContent=v;b.onclick=()=>field.value=key==='tags'?[...new Set((field.value+', '+v).split(',').map(x=>x.trim()).filter(Boolean))].join(', '):v;target.append(b)})}catch(e){target.textContent=e.message}}
document.getElementById('title-ai').onclick=()=>suggest('/api/ai/titles',{topic:document.getElementById('content').value||document.getElementById('title').value},document.getElementById('title-results'),'suggestions',document.getElementById('title'));
document.getElementById('tags-ai').onclick=()=>suggest('/api/ai/tags',{content:document.getElementById('content').value},document.getElementById('tag-results'),'tags',document.getElementById('tags'));
</script>"""
@app.route("/post/new",methods=["GET","POST"])
@login_required
def new_post():
 if request.method=="POST":
  title=request.form.get("title","").strip(); content=request.form.get("content","").strip()
  if not title or not content: flash("Title and content are required.","danger")
  elif len(title)>180: flash("Title must be 180 characters or fewer.","danger")
  else:
   p=Post(title=title,content=content,tags=request.form.get("tags","")[:300],is_published=request.form.get("is_published")=="on",author=current_user); db.session.add(p); db.session.commit(); flash("Post saved.","success"); return redirect(url_for("dashboard"))
 return page(EDITOR,"Write a post",heading="Write a post",p=None)
@app.route("/post/<int:pid>")
def view_post(pid):
 p=db.session.get(Post,pid)
 if not p or (not p.is_published and (not current_user.is_authenticated or current_user.id!=p.user_id)): abort(404)
 body="""<article class=article><a href='{{ url_for("home") }}'>← Back to stories</a><p class='eyebrow mt-5'>A COMMUNITY STORY · {{ p.created_at.strftime('%d %b %Y') }}</p><h1 class='my-3'>{{ p.title }}</h1><p class=muted>By {{ p.author.username }}</p>{% for t in p.tags.split(',') if t.strip() %}<span class=tag>#{{ t.strip() }}</span>{% endfor %}<div class='content mt-4'>{{ p.content }}</div>{% if current_user.is_authenticated and current_user.id==p.user_id %}<a class='btn btn-outline-dark rounded-pill mt-4' href='{{ url_for("edit_post",pid=p.id) }}'>Edit your post</a>{% endif %}</article>"""
 return page(body,p.title,p=p)
@app.route("/post/<int:pid>/edit",methods=["GET","POST"])
@login_required
def edit_post(pid):
 p=own(pid)
 if request.method=="POST":
  title=request.form.get("title","").strip(); content=request.form.get("content","").strip()
  if not title or not content: flash("Title and content are required.","danger")
  elif len(title)>180: flash("Title is too long.","danger")
  else:
   p.title=title;p.content=content;p.tags=request.form.get("tags","")[:300];p.is_published=request.form.get("is_published")=="on";db.session.commit();flash("Changes saved.","success");return redirect(url_for("dashboard"))
 return page(EDITOR,"Edit post",heading="Edit your post",p=p)
@app.route("/post/<int:pid>/delete",methods=["POST"])
@login_required
def delete_post(pid):
 p=own(pid);db.session.delete(p);db.session.commit();flash("Post deleted.","info");return redirect(url_for("dashboard"))

def ai(prompt):
 url=os.getenv("AI_API_URL","").strip();key=os.getenv("AI_API_KEY","").strip();model=os.getenv("AI_MODEL","").strip()
 if not(url and key and model):return None
 r=requests.post(url,headers={"Authorization":"Bearer "+key},json={"model":model,"messages":[{"role":"system","content":"You are a concise writing assistant. Return only requested suggestions."},{"role":"user","content":prompt}],"temperature":0.7},timeout=25);r.raise_for_status();return r.json()["choices"][0]["message"]["content"].strip()
@app.route("/api/ai/titles",methods=["POST"])
@login_required
def titles():
 topic=str((request.get_json(silent=True) or {}).get("topic","")).strip()[:500]
 if len(topic)<3:return jsonify(error="Enter a topic or some blog content first."),400
 try:
  result=ai("Suggest 5 engaging blog titles, one per line, no numbering. Topic: "+topic)
  if result:return jsonify(suggestions=[x.strip(" -*0123456789.\\t") for x in result.splitlines() if x.strip()][:5],source="ai")
 except (requests.RequestException,KeyError,ValueError):app.logger.exception("AI title request failed");return jsonify(error="AI service unavailable. Check your AI settings."),502
 words=re.findall(r"[A-Za-z0-9']+",topic); phrase=" ".join(words[:9]).title() or "Your Next Story"
 return jsonify(suggestions=[f"The Story Behind {phrase}",f"What You Should Know About {phrase}",f"A Beginner's Guide to {phrase}",f"Lessons Learned from {phrase}",f"Exploring {phrase}"],source="built-in")
@app.route("/api/ai/tags",methods=["POST"])
@login_required
def tags():
 content=str((request.get_json(silent=True) or {}).get("content","")).strip()[:5000]
 if len(content)<20:return jsonify(error="Write at least 20 characters before generating tags."),400
 try:
  result=ai("Suggest 5 to 8 relevant short tags, comma-separated only. Content: "+content)
  if result:return jsonify(tags=[x.strip().lstrip("#") for x in re.split(r"[,\\n]",result) if x.strip()][:8],source="ai")
 except (requests.RequestException,KeyError,ValueError):app.logger.exception("AI tag request failed");return jsonify(error="AI service unavailable. Check your AI settings."),502
 stop={"this","that","with","from","have","your","about","there","their","will","would","could","should","into","when","what","where","which","while","been","were","they","them","then","than","also","very","just","more","some","such","only","over","under","each","because","through","after","before","these","those","blog"}
 counts={}
 for w in re.findall(r"[a-zA-Z]{4,}",content.lower()):
  if w not in stop:counts[w]=counts.get(w,0)+1
 return jsonify(tags=[w for w,n in sorted(counts.items(),key=lambda x:(-x[1],x[0]))[:8]],source="built-in")
@app.errorhandler(404)
def missing(e):return page("<div class='panel text-center py-5'><h1>404 — Page not found</h1><a href='{{ url_for(\"home\") }}'>Back home</a></div>","Not found"),404
with app.app_context():db.create_all()
if __name__=="__main__":app.run(debug=os.getenv("FLASK_DEBUG","false").lower()=="true")
