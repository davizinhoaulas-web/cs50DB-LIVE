from rt_helper import parse_rt
import os
from cs50 import SQL
from flask import Flask, redirect, render_template, request, session
from flask_session import Session
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)
db = SQL("sqlite:///movies.db")

def get_catalog(mtype, query):
    base = "SELECT movies.*, ROUND(AVG(reviews.rating), 1) AS avg_rating FROM movies LEFT JOIN reviews ON movies.id = reviews.movie_id "
    if query:
        like = f"%{query}%"
        return db.execute(base + "WHERE (movies.title LIKE ? OR movies.genre LIKE ? OR movies.cast_list LIKE ?) GROUP BY movies.id ORDER BY movies.title ASC", like, like, like)
    return db.execute(base + "WHERE movies.media_type = ? GROUP BY movies.id ORDER BY movies.title ASC", mtype)

@app.route("/")
def index():
    if not session.get("user_id"): return redirect("/profiles")
    q = request.args.get("q")
    return render_template("index.html", movies=get_catalog("movie", q), active_tab="search" if q else "movies")

@app.route("/series")
def series():
    if not session.get("user_id"): return redirect("/profiles")
    q = request.args.get("q")
    return render_template("index.html", movies=get_catalog("series", q), active_tab="search" if q else "series")

@app.route("/profiles")
def profiles():
    users = db.execute("SELECT * FROM users WHERE id = ?", session["user_id"]) if session.get("user_id") else []
    return render_template("profiles.html", users=users, active_tab="profiles")

@app.route("/switch/<int:user_id>")
def switch_profile(user_id):
    rows = db.execute("SELECT * FROM users WHERE id = ?", user_id)
    if rows:
        session["user_id"] = rows[0]["id"]
        session["username"] = rows[0]["username"]
        session["avatar"] = rows[0].get("avatar") or "nwh.jpg"
        return redirect("/")
    return redirect("/profiles")

@app.route("/profile", methods=["GET", "POST"])
def profile():
    if not session.get("user_id"): return redirect("/profiles")
    avatars = sorted([f for f in os.listdir("static/avatars") if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))])
    if request.method == "POST":
        chosen = request.form.get("avatar")
        if chosen in avatars:
            db.execute("UPDATE users SET avatar = ? WHERE id = ?", chosen, session["user_id"])
            session["avatar"] = chosen
        return redirect("/profiles")
    return render_template("profile.html", avatars=avatars, active_tab="profile")

@app.route("/register", methods=["GET", "POST"])
def register():
    avatars = sorted([f for f in os.listdir("static/avatars") if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))])
    if request.method == "POST":
        u, p, c = request.form.get("username", "").strip(), request.form.get("password"), request.form.get("confirmation")
        av = request.form.get("avatar") or "nwh.jpg"
        p = (p or "").strip()
        c = (c or "").strip()
        if not u or not p or not c:
            return render_template("register.html", error="Preencha usuário, senha e confirmação.", avatars=avatars)
        if p != c:
            return render_template("register.html", error="As senhas digitadas não são iguais.", avatars=avatars)
        try:
            uid = db.execute("INSERT INTO users (username, hash, avatar) VALUES (?, ?, ?)", u, generate_password_hash(p), av)
            print(f"\n🎉 [NOVA CONTA] {u} foi criada!\n", flush=True)
            session["user_id"], session["username"], session["avatar"] = uid, u, av
            return redirect("/")
        except ValueError:
            return render_template("register.html", error="That username is already taken.", avatars=avatars)
    return render_template("register.html", avatars=avatars)

@app.route("/login", methods=["GET", "POST"])
def login():
    session.clear()
    if request.method == "POST":
        u, p = request.form.get("username", "").strip(), request.form.get("password")
        rows = db.execute("SELECT * FROM users WHERE username = ?", u)
        if len(rows) != 1 or not check_password_hash(rows[0]["hash"], p):
            return render_template("login.html", error="Invalid username or password.")
        session["user_id"], session["username"], session["avatar"] = rows[0]["id"], rows[0]["username"], rows[0].get("avatar") or "nwh.jpg"
        return redirect("/")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/profiles")

@app.route("/movie/<int:movie_id>", methods=["GET", "POST"])
def movie(movie_id):
    if not session.get("user_id"): return redirect("/profiles")
    if request.method == "POST":
        r, c = request.form.get("rating"), request.form.get("comment")
        if r and 1 <= int(r) <= 5:
            db.execute("INSERT INTO reviews (user_id, movie_id, rating, comment) VALUES (?, ?, ?, ?)", session["user_id"], movie_id, int(r), c)
        return redirect(f"/movie/{movie_id}")
    rows = db.execute("SELECT movies.*, ROUND(AVG(reviews.rating), 1) AS avg_rating FROM movies LEFT JOIN reviews ON movies.id = reviews.movie_id WHERE movies.id = ? GROUP BY movies.id", movie_id)
    if not rows: return redirect("/")
    reviews = db.execute("SELECT reviews.*, users.username, users.avatar FROM reviews JOIN users ON reviews.user_id = users.id WHERE reviews.movie_id = ? ORDER BY reviews.id DESC", movie_id)
    tab = "series" if rows[0].get("media_type") == "series" else "movies"
    return render_template("movie.html", movie=rows[0], reviews=reviews, active_tab=tab)

@app.route("/admin_add", methods=["GET", "POST"])
def admin_add():
    if session.get("username") != "ADMIN":
        return redirect("/")
    if request.method == "POST":
        f = request.form
        title = (f.get("title") or "").strip()
        rt = parse_rt((f.get("rt_url") or "").strip())
        if title:
            nid = db.execute(
                """INSERT INTO movies (title, year, genre, synopsis, poster_url, backdrop_url, duration, cast_list, where_to_watch, rt_score, media_type)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                title, (f.get("year") or "2026").strip(), rt["genre"] or "Cinema",
                (f.get("synopsis") or "").strip(), (f.get("poster_url") or "/static/camerazinhaamarela.jpg").strip(),
                (f.get("backdrop_url") or "").strip(), rt["duration"], rt["cast_list"],
                rt["where_to_watch"], rt["rt_score"], f.get("media_type") or "movie"
            )
            return redirect(f"/movie/{nid}")
    return render_template("admin_add.html", active_tab="admin_add")

@app.route("/admin_edit")
def admin_edit_list():
    if session.get("username") != "ADMIN":
        return redirect("/")
    q = (request.args.get("q") or "").strip()
    items = db.execute("SELECT * FROM movies WHERE title LIKE ? ORDER BY title ASC", f"%{q}%") if q else db.execute("SELECT * FROM movies ORDER BY title ASC")
    return render_template("admin_edit_list.html", items=items, q=q, active_tab="admin_edit")

@app.route("/admin_edit/<int:movie_id>", methods=["GET", "POST"])
def admin_edit(movie_id):
    if session.get("username") != "ADMIN":
        return redirect("/")
    rows = db.execute("SELECT * FROM movies WHERE id = ?", movie_id)
    if not rows:
        return redirect("/admin_edit")
    m = rows[0]
    if request.method == "POST":
        if request.form.get("action") == "delete":
            db.execute("DELETE FROM reviews WHERE movie_id = ?", movie_id)
            db.execute("DELETE FROM movies WHERE id = ?", movie_id)
            return redirect("/admin_edit")
        f = request.form
        rt = parse_rt((f.get("rt_url") or "").strip())
        db.execute(
            """UPDATE movies SET title=?, year=?, media_type=?, seasons=?, poster_url=?, backdrop_url=?, synopsis=?, genre=?, duration=?, cast_list=?, where_to_watch=?, imdb_score=?, rt_score=?, release_date=?, awards=? WHERE id=?""",
            (f.get("title") or m["title"]).strip(), (f.get("year") or "").strip(), f.get("media_type") or "movie",
            (f.get("seasons") or "").strip() or None, (f.get("poster_url") or "").strip(), (f.get("backdrop_url") or "").strip(),
            (f.get("synopsis") or "").strip(), rt["genre"] or (f.get("genre") or "").strip(),
            rt["duration"] or (f.get("duration") or "").strip(), rt["cast_list"] or (f.get("cast_list") or "").strip(),
            rt["where_to_watch"] or (f.get("where_to_watch") or "").strip(), (f.get("imdb_score") or "").strip() or None,
            rt["rt_score"] or (f.get("rt_score") or "").strip() or None, (f.get("release_date") or "").strip() or None,
            (f.get("awards") or "").strip() or None, movie_id
        )
        return redirect(f"/movie/{movie_id}")
    return render_template("admin_edit_form.html", m=m, active_tab="admin_edit")


@app.route("/feed")
def feed():
    all_reviews = db.execute("""
        SELECT reviews.*, users.username, users.avatar, movies.title, movies.id AS mid
        FROM reviews
        JOIN users ON reviews.user_id = users.id
        JOIN movies ON reviews.movie_id = movies.id
        ORDER BY reviews.id DESC
        LIMIT 50
    """)
    return render_template("feed.html", reviews=all_reviews, active_tab="feed")
