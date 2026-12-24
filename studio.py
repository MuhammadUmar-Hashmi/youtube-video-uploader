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
import channels
import concrete
import wave
from functools import wraps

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
    channels.migrate(home,db)
    db("UPDATE project SET stage='Interrupted. Check YouTube before retrying.',busy=0 WHERE busy=1")


def styles():
    return sorted(p.name for p in (PACK / "styles").glob("*") if (p / "example").is_dir())


def account():
    return next((a for a in channels.profiles(home,db) if a["active"]), {})


def scoped(fn):
    @wraps(fn)
    def guarded(*args, **kwargs):
        with lock:
            current = account().get("id","")
            if request.headers.get("X-Channel","") != current:
                raise ValueError("Channel changed. Reload before continuing.")
            return fn(*args, **kwargs)
    return guarded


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
    with lock:
        active = account()
        profiles = channels.profiles(home,db)
        rows = db("SELECT * FROM project WHERE workspace=? ORDER BY rowid DESC",(active.get("id",""),))
    for row in rows:
        folder = home / row["id"]
        if (folder/"audio.json").is_file():
            row["mix"] = json.loads((folder/"audio.json").read_text())
        if row["style"]=="concrete":
            row["source"] = concrete.SOURCE
        row.update(ready=(folder / "video.mp4").exists(),
                   sheet=(folder / "review/all.jpg").exists())
        if row["style"] == "orbit":
            script = json.loads((folder / "script.json").read_text(encoding="utf8"))
            row["script"] = "\n".join(line["text"] for line in script["lines"])
        if row["style"] in ("mystery-1","mystery-2","concrete"):
            script = json.loads((folder / "script.json").read_text(encoding="utf8"))
            row["script"] = "\n".join(line["text"] for line in script["lines"])
            row["voice"] = script["voice"]
            row["shots"] = [line["shot"] for line in script["lines"]]
    return dict(rows=rows, account=active, channels=profiles, auth=auth,
                configured=(home / "client_secret.json").is_file())


def login(editing, expected):
    global auth
    try:
        data = youtube.connect(home, editing, expected)
        with lock:
            channels.install(home, db, data)
        auth = ""
    except Exception as exc:
        auth = f"Sign-in failed ({type(exc).__name__}). Check the Desktop client, test user and consent."


@app.post("/account/<action>")
@scoped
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
            threading.Thread(target=login, args=(action=="upgrade",account().get("id")), daemon=True).start()
        elif action == "disconnect":
            if not account(): raise ValueError("No channel selected.")
            cid = account()["id"]
            channels.directory(home,cid).joinpath("account.json").unlink()
            auth = ""
            remaining = channels.profiles(home,db)
            channels.select(db, remaining[0]["id"] if remaining else "")
        elif action == "switch":
            cid = request.form.get("id")
            if not any(a["id"]==cid for a in channels.profiles(home,db)):
                raise ValueError("Unknown channel.")
            channels.select(db,cid)
        elif action == "settings":
            d = request.form
            if not account() or d["voice"] not in ("am_fenrir","am_michael","am_puck") or d["category"] not in ("27","28","24","22"):
                raise ValueError("Invalid channel preferences.")
            if len(d["brand"])>32 or len(d["footer"])>500 or any(c in d["footer"] for c in "<>"):
                raise ValueError("Check branding or default description.")
            db("UPDATE profile SET brand=?,footer=?,voice=?,category=? WHERE active=1",
               (d["brand"].strip(),d["footer"],d["voice"],d["category"]))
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
@scoped
def create():
    a = account()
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
          or (style in ("mystery-1","mystery-2","concrete") and "tall-tale" in styles())):
        base = style
        if style in ("mystery-1","mystery-2","concrete"):
            base = "tall-tale"
        if style == "orbit":
            base = "inside-out"
            lines = narration()
        shutil.copytree(PACK / "styles" / base / "example", folder)
        if style in ("mystery-1","mystery-2","concrete"):
            if style=="concrete":
                concrete.install(folder,a.get("brand") or a.get("title",""))
            else:
                stories.install(folder, int(style[-1]))
        if style == "orbit":
            shutil.copyfile(ROOT / "orbit.js", folder / "src/shots.js")
            (folder / "script.json").write_text(json.dumps(dict(
                title=name, voice=a.get("voice","am_michael"), music="bed", lines=lines)), encoding="utf8")
        for sub in ["review", "renders"]:
            (folder / sub).mkdir(exist_ok=True)
        (folder / "brief.txt").write_text(name, encoding="utf8")
    else:
        raise ValueError("Unknown template.")
    if style.startswith("mystery") and a:
        f = folder / "script.json"
        f.write_text(json.dumps(dict(json.loads(f.read_text("utf8")),voice=a["voice"])),encoding="utf8")
    db("INSERT INTO project(id,title,style,stage,workspace,description) VALUES(?,?,?,?,?,?)",
       (uid, name, style, "Ready" if style == "mp4" else "Draft", a.get("id",""),a.get("footer","")))
    return {"id": uid}


def project(uid):
    rows = db("SELECT * FROM project WHERE id=?", (uid,))
    if not rows:
        abort(404)
    return rows[0]


@app.get("/media/<uid>/<kind>")
def media(uid, kind):
    if project(uid)["workspace"] != account().get("id",""):
        abort(404)
    path = home / uid / {"voice":"voice.wav","effects":"effects.wav","music":"music.wav","movie": "video.mp4", "sheet": "review/all.jpg"}.get(kind, "missing")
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
            row["category"] = db("SELECT category FROM profile WHERE id=?",(row["owner"],))[0]["category"]
            video, scheduled = youtube.upload(channels.directory(home,row["owner"]), home / uid / "video.mp4", row, progress)
            stage = "Scheduled" if scheduled else "Uploaded · check visibility in Studio"
    except Exception as exc:
        stage = str(exc) if action == "render" and isinstance(exc, ValueError) else (
            f"{action} failed ({type(exc).__name__}). " +
            ("Check YouTube Studio before retrying." if action != "render" else "Check render.log."))
    db("UPDATE project SET busy=0, stage=?, video=? WHERE id=?", (stage, video, uid))


def save_audio(folder,action):
    files = {k:request.files.get("track_"+k) for k in ("voice","music","effects")}
    files = {k:v for k,v in files.items() if v}
    path = folder/"audio.json"
    if not files and "musicLevel" not in request.form:
        return False
    old = json.loads(path.read_text()) if path.exists() else {}
    if not old and len(files)!=3:
        raise ValueError("Attach all three WAV tracks for your first mix.")
    cfg = dict(old,music=int(request.form["musicLevel"]),effects=int(request.form["fxLevel"]),cues=[])
    if not -40<=cfg["music"]<=-25 or not -40<=cfg["effects"]<=-20:
        raise ValueError("Check audio levels.")
    for line in request.form.get("cues","").splitlines():
        if not line.strip(): continue
        t,a,b,g = map(float,line.split(","))
        if not (0<=t<7200 and 0<=a<b<=7200 and -60<=g<=10) or len(cfg["cues"])>=150:
            raise ValueError("Check cue times and gain.")
        cfg["cues"].append([t,a,b,g])
    if not files and cfg==old:
        return False
    if action!="save" or project(folder.name)["style"]=="mp4":
        raise ValueError("Save audio changes separately before rendering or uploading.")
    for k,f in files.items():
        try:
            with wave.open(f.stream,"rb") as w:
                if not 0<w.getnframes()<=w.getframerate()*7200:
                    raise ValueError("Invalid track duration.")
        except (wave.Error,EOFError):
            raise ValueError("Use uncompressed PCM WAV files.")
        f.stream.seek(0)
        f.save(folder/(k+".tmp"))
    for k in files:
        (folder/(k+".tmp")).replace(folder/(k+".wav"))
    path.write_text(json.dumps(cfg))
    db("UPDATE project SET stage='Audio changed - render again',owner='' WHERE id=?",(folder.name,))
    return True


@app.post("/project/<uid>/<action>")
@scoped
def update(uid, action):
    with lock:
        row = project(uid)
        if row["workspace"] != account().get("id",""):
            abort(404)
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
            if action != "edit" and row["style"] in ("orbit","mystery-1","mystery-2","concrete") and "script" in data:
                file = home / uid / "script.json"
                script = json.loads(file.read_text(encoding="utf8"))
                lines = narration()
                changed = script["lines"] != lines
                if row["style"]!="orbit":
                    voice = data.get("voice", script["voice"])
                    if voice not in ("am_fenrir","am_michael","am_puck"):
                        raise ValueError("Unknown narrator.")
                    if len(lines) != len(script["lines"]):
                        raise ValueError("Keep one line per existing shot.")
                    lines = [dict(old, **new) for old,new in zip(script["lines"],lines)]
                    changed = script["lines"] != lines or script["voice"] != voice
                    script["voice"] = voice
                if changed:
                    if (home/uid/"audio.json").exists() and not request.files.get("track_voice"):
                        raise ValueError("Attach updated voice audio with the new script.")
                    if action == "upload":
                        raise ValueError("Render the updated narration before uploading.")
                    script.update(lines=lines, title=name)
                    row["stage"] = "Script changed · render again"
            if action!="edit":
                rewrite = row["stage"].startswith("Script changed")
                if save_audio(home/uid,action):
                    row["stage"]="Audio changed · render again"
                if rewrite and "script" in data and row["style"] in ("orbit","mystery-1","mystery-2","concrete"):
                    tmp = file.with_suffix(".tmp")
                    tmp.write_text(json.dumps(script), encoding="utf8")
                    tmp.replace(file)
                    db("UPDATE project SET stage=?,owner='' WHERE id=?",(row["stage"],uid))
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
                if action == "upload" and (mode == "keep" or row["stage"] != "Ready"):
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
                        result = youtube.edit(channels.directory(home,owner),row,name,desc,mode,when)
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
