"""Local channel profiles. Credentials stay on disk outside the project tree."""
import json
import re
import youtube


def directory(home, channel):
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,128}', channel):
        raise ValueError('Invalid channel ID.')
    return home / 'channels' / channel.encode('ascii').hex()


def install(home, db, data):
    cid = data['id']
    folder = directory(home, cid)
    folder.mkdir(parents=True, exist_ok=True)
    tmp = folder / 'account.tmp'
    tmp.write_text(json.dumps(data), encoding='utf8')
    tmp.replace(folder / 'account.json')
    db("INSERT INTO profile(id,title) VALUES(?,?) ON CONFLICT(id) DO UPDATE SET title=excluded.title",
       (cid, data['title']))
    db("UPDATE project SET workspace=? WHERE workspace='' AND (owner='' OR owner=?)", (cid,cid))
    select(db, cid)


def select(db, cid):
    db("UPDATE profile SET active=(id=?)", (cid,))


def migrate(home, db):
    db("""CREATE TABLE IF NOT EXISTS profile(id TEXT PRIMARY KEY,title TEXT,
          active INTEGER DEFAULT 0,brand TEXT DEFAULT '',voice TEXT DEFAULT 'am_fenrir',
          category TEXT DEFAULT '27',footer TEXT DEFAULT '')""")
    if not any(c['name']=='workspace' for c in db('PRAGMA table_info(project)')):
        db("ALTER TABLE project ADD COLUMN workspace TEXT DEFAULT ''")
    db("UPDATE project SET workspace=owner WHERE workspace='' AND owner!=''")
    old = home / 'account.json'
    if old.exists():
        install(home,db,json.loads(old.read_text(encoding='utf8')))
        old.unlink()


def profiles(home, db):
    result = []
    for row in db("SELECT * FROM profile ORDER BY rowid"):
        file = directory(home,row['id']) / 'account.json'
        if file.exists():
            info = json.loads(file.read_text(encoding='utf8'))
            if info['id'] != row['id']:
                raise ValueError('Channel credentials mismatch.')
            row['editing'] = youtube.EDIT in info['token'].get('scopes',[])
            result.append(row)
    return result
