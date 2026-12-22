import json
import secrets
import shutil
import sqlite3
import threading
import sys
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timezone, timedelta
from flask import Flask, request, abort, render_template, send_file
from prepare import PACK, ROOT
from render import render
import youtube
import stories

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024**3
home = ROOT / ".studio"
worker = ThreadPoolExecutor(max_workers=1)
lock = threading.RLock()
key = secrets.token_urlsafe(32)
auth = ""


def db(sql, values=()):
    with closing(sqlite3.connect(home / "studio.sqlite")) as con, con:
        con.row_factory = sqlite3.Row
        return [dict(row) for row in con.execute(sql, values).fetchall()]


def init():
    home.mkdir(exist_ok=True)
    db("""CREATE TABLE IF NOT EXISTS project(
        id TEXT PRIMARY KEY, title TEXT, style TEXT, description TEXT DEFAULT '',
        stage TEXT DEFAULT 'Draft', busy INTEGER DEFAULT 0, video TEXT DEFAULT '',
        owner TEXT DEFAULT '', publish TEXT DEFAULT '', kids INTEGER DEFAULT 0,
        synthetic INTEGER DEFAULT 0)""")
    db("UPDATE project SET stage='Interrupted. Check YouTube before retrying.',busy=0 WHERE busy=1")


def styles():
    return sorted(p.name for p in (PACK / "styles").glob("*") if (p / "example").is_dir())


def account():
    file = home / "account.json"
    if not file.exists():
        return {}
    data = json.loads(file.read_text(encoding="utf8"))
    return dict(title=data["title"], id=data["id"],
                editing=youtube.EDIT in data["token"].get("scopes", []))


@app.before_request
def protect():
    if request.host != app.config.get("STUDIO_HOST","127.0.0.1:8787"):
        abort(403)
    if request.method == "POST" and request.headers.get("X-Studio") != key:
        abort(403)


@app.after_request
def headers(res):
    res.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'; base-uri 'none'"
    res.headers["X-Content-Type-Options"] = "nosniff"
    res.headers["Cache-Control"] = "no-store"
    return res


@app.errorhandler(ValueError)
def invalid(exc):
    return str(exc), 400, {"Content-Type": "text/plain"}


@app.get("/")
def index():
    return render_template("index.html", key=key, styles=styles())


@app.get("/state")
def state():
    rows = db("SELECT * FROM project ORDER BY rowid DESC")
    for row in rows:
        folder = home / row["id"]
        row.update(ready=(folder / "video.mp4").exists(),
                   sheet=(folder / "review/all.jpg").exists())
        if row["style"] == "orbit":
            script = json.loads((folder / "script.json").read_text(encoding="utf8"))
            row["script"] = "\n".join(line["text"] for line in script["lines"])
        if row["style"] in ("mystery-1","mystery-2"):
            script = json.loads((folder / "script.json").read_text(encoding="utf8"))
            row["script"] = "\n".join(line["text"] for line in script["lines"])
            row["voice"] = script["voice"]
            row["shots"] = [line["shot"] for line in script["lines"]]
    return dict(rows=rows, account=account(), auth=auth,
                configured=(home / "client_secret.json").is_file())


def login(editing):
    global auth
    try:
        youtube.connect(home, editing)
        auth = ""
    except Exception as exc:
        auth = f"Sign-in failed ({type(exc).__name__}). Check the Desktop client, test user and consent."


@app.post("/account/<action>")
def manage(action):
    global auth
    with lock:
        if auth == "Waiting for Google" or db("SELECT 1 FROM project WHERE busy=1 AND owner!=''"):
            raise ValueError("Wait for the active YouTube operation.")
        if action in ("connect","upgrade"):
            if action == "upgrade" and not account():
                raise ValueError("Connect your channel first.")
            if not (home / "client_secret.json").is_file():
                raise ValueError("Add the desktop client file first.")
            auth = "Waiting for Google"
            threading.Thread(target=login, args=(action=="upgrade",), daemon=True).start()
        elif action == "disconnect":
            (home / "account.json").unlink(missing_ok=True)
            auth = ""
        else:
            abort(404)
    return {}


def title():
    name = request.form.get("title", "").strip()
    if not 1 <= len(name) <= 100 or any(c in name for c in "<>"):
        raise ValueError("Use a title of 1–100 characters without angle brackets.")
    return name


def narration():
    lines = [dict(text=t.strip()) for t in request.form.get("script","").splitlines() if t.strip()]
    if not lines or len(lines)>30 or any(len(t["text"])>180 for t in lines):
        raise ValueError("Use 1–30 narration lines of up to 180 characters each.")
    return lines


@app.post("/new")
def create():
    name = title()
    uid = secrets.token_hex(8)
    folder = home / uid
    style = request.form["style"]
    if style == "mp4":
        file = request.files.get("file")
        if not file or file.stream.read(8)[4:] != b"ftyp":
            raise ValueError("Choose a valid MP4 file.")
        file.stream.seek(0)
        folder.mkdir()
        file.save(folder / "video.mp4")
    elif (style in styles() or (style == "orbit" and "inside-out" in styles())
          or (style in ("mystery-1","mystery-2") and "tall-tale" in styles())):
        base = style
        if style in ("mystery-1","mystery-2"):
            base = "tall-tale"
        if style == "orbit":
            base = "inside-out"
            lines = narration()
        shutil.copytree(PACK / "styles" / base / "example", folder)
        if style in ("mystery-1","mystery-2"):
            stories.install(folder, int(style[-1]))
        if style == "orbit":
            shutil.copyfile(ROOT / "orbit.js", folder / "src/shots.js")
            (folder / "script.json").write_text(json.dumps(dict(
                title=name, voice="am_michael", music="bed", lines=lines)), encoding="utf8")
        for sub in ["review", "renders"]:
            (folder / sub).mkdir(exist_ok=True)
        (folder / "brief.txt").write_text(name, encoding="utf8")
    else:
        raise ValueError("Unknown template.")
    db("INSERT INTO project(id,title,style,stage) VALUES(?,?,?,?)",
       (uid, name, style, "Ready" if style == "mp4" else "Draft"))
    return {"id": uid}


def project(uid):
    rows = db("SELECT * FROM project WHERE id=?", (uid,))
    if not rows:
        abort(404)
    return rows[0]


@app.get("/media/<uid>/<kind>")
def media(uid, kind):
    project(uid)
    path = home / uid / {"movie": "video.mp4", "sheet": "review/all.jpg"}.get(kind, "missing")
    if not path.is_file():
        abort(404)
    return send_file(path, conditional=True)


def work(uid, action, mode="private"):
    def progress(stage):
        db("UPDATE project SET stage=? WHERE id=?", (stage, uid))
    video = ""
    try:
        if action in ("render","pipeline"):
            render(home / uid, progress)
            stage = "Ready"
        if action in ("upload","pipeline"):
            row = project(uid)
            row["visibility"] = mode if action == "upload" else "private"
            progress("Uploading")
            video, scheduled = youtube.upload(home, home / uid / "video.mp4", row, progress)
            stage = "Scheduled" if scheduled else "Uploaded · check visibility in Studio"
    except Exception as exc:
        stage = str(exc) if action == "render" and isinstance(exc, ValueError) else (
            f"{action} failed ({type(exc).__name__}). " +
            ("Check YouTube Studio before retrying." if action != "render" else "Check render.log."))
    db("UPDATE project SET busy=0, stage=?, video=? WHERE id=?", (stage, video, uid))


@app.post("/project/<uid>/<action>")
def update(uid, action):
    with lock:
        row = project(uid)
        if row["busy"] or bool(row["video"]) != (action == "edit"):
            raise ValueError("This project is locked.")
        mode = request.form.get("visibility", "private")
        if mode not in ("private","public","schedule","keep"):
            raise ValueError("Unknown visibility.")
        if action == "render":
            if row["style"] == "mp4":
                abort(400)
            db("UPDATE project SET busy=1,stage='Queued',owner='' WHERE id=?", (uid,))
        elif action in ("save", "upload", "pipeline", "edit"):
            data = request.form
            name = title()
            if action != "edit" and row["style"] in ("orbit","mystery-1","mystery-2") and "script" in data:
                file = home / uid / "script.json"
                script = json.loads(file.read_text(encoding="utf8"))
                lines = narration()
                changed = script["lines"] != lines
                if row["style"].startswith("mystery"):
                    voice = data.get("voice", script["voice"])
                    if voice not in ("am_fenrir","am_michael","am_puck"):
                        raise ValueError("Unknown narrator.")
                    if len(lines) != len(script["lines"]):
                        raise ValueError("Keep one line per existing shot.")
                    lines = [dict(old, **new) for old,new in zip(script["lines"],lines)]
                    changed = script["lines"] != lines or script["voice"] != voice
                    script["voice"] = voice
                if changed:
                    if action == "upload":
                        raise ValueError("Render the updated narration before uploading.")
                    script.update(lines=lines, title=name)
                    tmp = file.with_suffix(".tmp")
                    tmp.write_text(json.dumps(script), encoding="utf8")
                    tmp.replace(file)
                    row["stage"] = "Script changed · render again"
            desc = data.get("description", "")
            if len(desc.encode()) > 5000 or any(c in desc for c in "<>"):
                raise ValueError("Description must fit 5000 bytes and contain no angle brackets.")
            when = data.get("publish", "")
            if bool(when) != (mode == "schedule"):
                raise ValueError("Choose a schedule and release time together.")
            if action == "pipeline" and (mode != "private" or row["style"] == "mp4"):
                raise ValueError("Automatic rendering supports private projects only.")
            owner = row["owner"] if row["stage"].startswith(("upload failed", "Interrupted")) else ""
            if action == "save" and owner:
                owner = ""
                row["stage"] = "Ready"
            upload = action in ("upload","pipeline","edit")
            if upload:
                if action == "upload" and (mode == "keep" or (row["stage"] != "Ready" and not row["owner"])):
                    raise ValueError("Complete a successful render first.")
                owner = account().get("id")
                if not owner or owner != data.get("owner") or auth == "Waiting for Google":
                    raise ValueError("Connect and confirm your channel.")
                if data.get("approved") != "yes" or (action == "upload" and not (home / uid / "video.mp4").is_file()):
                    raise ValueError("Review and approve the finished MP4 first.")
                if when:
                    date = datetime.fromisoformat(when)
                    if not date.tzinfo or date < datetime.now(timezone.utc) + timedelta(minutes=10):
                        raise ValueError("Schedule at least ten minutes ahead.")
                if action == "edit":
                    if owner != row["owner"] or not account().get("editing"):
                        raise ValueError("Enable editing for the original channel.")
                    try:
                        result = youtube.edit(home,row,name,desc,mode,when)
                    except ValueError:
                        raise
                    except Exception:
                        raise ValueError("Could not verify the update. Check YouTube Studio before retrying.")
                    status = result["status"]
                    stage = "Scheduled" if status.get("publishAt") else status["privacyStatus"].title()
                    db("UPDATE project SET title=?,description=?,stage=?,publish=? WHERE id=?",
                       (result["snippet"]["title"],result["snippet"].get("description",""),
                        stage,status.get("publishAt",""),uid))
                    return dict(visibility=stage)
            db("""UPDATE project SET title=?,description=?,kids=?,synthetic=?,publish=?,
               owner=?,busy=?,stage=? WHERE id=?""",
               (name, desc, "kids" in data, "synthetic" in data, when, owner, upload,
                "Queued" if upload else row["stage"], uid))
            if not upload:
                return {}
        else:
            abort(404)
        worker.submit(work, uid, action, mode)
    return {}


if __name__ == "__main__":
    from waitress import create_server
    init()
    server = create_server(app, host="127.0.0.1", port=8787, max_request_body_size=2*1024**3)
    print("Beyond Ordinary Studio  http://127.0.0.1:8787", flush=True)
    if "--open" in sys.argv:
        webbrowser.open("http://127.0.0.1:8787")
    server.run()
