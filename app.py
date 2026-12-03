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
        title = (request.form.get("title") or "").strip()
        year = (request.form.get("year") or "2026").strip()
        poster_url = (request.form.get("poster_url") or "/static/camerazinhaamarela.jpg").strip()
        backdrop_url = (request.form.get("backdrop_url") or "").strip()
        synopsis = (request.form.get("synopsis") or "").strip()
        rt_url = (request.form.get("rt_url") or "").strip()
        media_type = request.form.get("media_type") or "movie"
        duration, cast_list, genre, rt_score = "", "", "Cinema", None

        if rt_url.startswith("http"):
            import urllib.request, re, json
            try:
                req = urllib.request.Request(rt_url, headers={"User-Agent": "Mozilla/5.0"})
                html = urllib.request.urlopen(req, timeout=8).read().decode("utf-8", errors="ignore")
                for blob in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
                    try:
                        data = json.loads(blob)
                        if isinstance(data, dict) and data.get("@type") in ("Movie", "TVSeries"):
                            actors = [a.get("name") for a in data.get("actor", []) if isinstance(a, dict) and a.get("name")]
                            if actors:
                                cast_list = ", ".join(actors[:8])
                            dur = data.get("duration") or ""
                            m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?", dur)
                            if m:
                                h, mn = int(m.group(1) or 0), int(m.group(2) or 0)
                                duration = f"{h * 60 + mn} min" if (h or mn) else ""
                            g = data.get("genre")
                            if isinstance(g, list) and g:
                                genre = ", ".join(g[:3])
                            elif isinstance(g, str) and g:
                                genre = g
                            ag = data.get("aggregateRating", {})
                            if isinstance(ag, dict) and ag.get("ratingValue"):
                                rt_score = f"{ag['ratingValue']}%"
                            break
                    except Exception:
                        pass
            except Exception:
                pass

        if title:
            nid = db.execute(
                """INSERT INTO movies (title, year, genre, synopsis, poster_url, backdrop_url, duration, cast_list, rt_score, media_type)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                title, year, genre, synopsis, poster_url, backdrop_url, duration, cast_list, rt_score, media_type
            )
            return redirect(f"/movie/{nid}")
    return render_template("admin_add.html", active_tab="admin_add")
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
        title = (f.get("title") or m["title"]).strip()
        year = (f.get("year") or "").strip()
        media_type = f.get("media_type") or "movie"
        seasons = (f.get("seasons") or "").strip() or None
        poster_url = (f.get("poster_url") or "").strip()
        backdrop_url = (f.get("backdrop_url") or "").strip()
        synopsis = (f.get("synopsis") or "").strip()
        genre = (f.get("genre") or "").strip()
        duration = (f.get("duration") or "").strip()
        cast_list = (f.get("cast_list") or "").strip()
        where_to_watch = (f.get("where_to_watch") or "").strip()
        imdb_score = (f.get("imdb_score") or "").strip() or None
        rt_score = (f.get("rt_score") or "").strip() or None
        release_date = (f.get("release_date") or "").strip() or None
        awards = (f.get("awards") or "").strip() or None
        rt_url = (f.get("rt_url") or "").strip()
        if rt_url.startswith("http"):
            import urllib.request, re, json
            try:
                req = urllib.request.Request(rt_url, headers={"User-Agent": "Mozilla/5.0"})
                html = urllib.request.urlopen(req, timeout=8).read().decode("utf-8", errors="ignore")
                for blob in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
                    data = json.loads(blob)
                    if isinstance(data, dict) and data.get("@type") in ("Movie", "TVSeries"):
                        actors = [a.get("name") for a in data.get("actor", []) if isinstance(a, dict) and a.get("name")]
                        if actors: cast_list = ", ".join(actors[:8])
                        mt = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?", data.get("duration") or "")
                        if mt:
                            h, mn = int(mt.group(1) or 0), int(mt.group(2) or 0)
                            if h or mn: duration = f"{h * 60 + mn} min"
                        g = data.get("genre")
                        if isinstance(g, list) and g: genre = ", ".join(g[:3])
                        elif isinstance(g, str) and g: genre = g
                        ag = data.get("aggregateRating", {})
                        if isinstance(ag, dict) and ag.get("ratingValue"): rt_score = f"{ag['ratingValue']}%"
                        break
            except Exception:
                pass
        db.execute("""UPDATE movies SET title=?, year=?, media_type=?, seasons=?, poster_url=?, backdrop_url=?, synopsis=?, genre=?, duration=?, cast_list=?, where_to_watch=?, imdb_score=?, rt_score=?, release_date=?, awards=? WHERE id=?""",
                   title, year, media_type, seasons, poster_url, backdrop_url, synopsis, genre, duration, cast_list, where_to_watch, imdb_score, rt_score, release_date, awards, movie_id)
        return redirect(f"/movie/{movie_id}")
    return render_template("admin_edit_form.html", m=m, active_tab="admin_edit")
