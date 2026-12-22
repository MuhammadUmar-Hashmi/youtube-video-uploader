import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
import studio as s
import youtube


class Studio(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        old = s.home
        self.addCleanup(setattr, s, "home", old)
        s.home = Path(d.name)
        s.init()
        self.c = s.app.test_client()

    def call(self, path, data=None, code=200):
        res = self.c.open(path, base_url="http://127.0.0.1:8787",
                          method="GET" if data is None else "POST",
                          headers={"X-Studio": s.key}, data=data)
        self.assertEqual(res.status_code, code, res.data[:100])
        return res

    def test_guards(self):
        self.assertEqual(self.c.get("/").status_code, 403)
        self.assertEqual(self.c.post("/new", base_url="http://127.0.0.1:8787").status_code, 403)
        self.call("/")
        self.call("/new", dict(title="invalid", style="../"), 400)
        self.call("/new", dict(title="invalid", style="mp4"), 400)

    def test_import(self):
        uid = self.call("/new", dict(title="Clip", style="mp4",
            file=(io.BytesIO(b"0000ftypisom"), "file.mp4"))).json["id"]
        self.call("/media/"+uid+"/movie").close()
        path = "/project/"+uid+"/"
        self.call(path+"save", dict(title="Edited"))
        self.assertEqual(s.project(uid)["title"], "Edited")
        (s.home/"account.json").write_text('{"id":"demo","title":"channel","token":{}}')
        self.assertNotIn("token", self.call("/state").json["account"])
        data = dict(title="Clip", owner="demo")
        self.call(path+"upload", data, 400)
        data["approved"] = "yes"
        self.call(path+"upload", dict(data, publish="2020-01-01T00:00:00Z"), 400)
        with patch.object(s.worker, "submit") as submit:
            self.call(path+"upload", data)
            self.call(path+"upload", data, 400)
            submit.assert_called_once()
        with patch.object(youtube, "upload", return_value=("abc", None)):
            s.work(uid, "upload")
        self.assertEqual(s.project(uid)["video"], "abc")
        self.call(path+"upload", data, 400)

    def test_request(self):
        (s.home/"account.json").write_text('{"token":{}}')
        api = MagicMock()
        insert = api.videos.return_value.insert
        insert.return_value.next_chunk.return_value = (None, {"id":"id"})
        api.channels.return_value.list.return_value.execute.return_value = {"items":[{"id":"demo"}]}
        with patch.object(youtube, "service", return_value=api), patch.object(youtube, "Credentials"), patch.object(youtube, "MediaFileUpload"):
            for when in ["", "2030-01-01T00:00:00Z"]:
                youtube.upload(s.home, "clip", dict(title="One", owner="demo", description="",
                    publish=when, kids=False, synthetic=True), print)
                status = insert.call_args.kwargs["body"]["status"]
                self.assertEqual(status["privacyStatus"], "private")
                self.assertEqual(status.get("publishAt",""), when)

    def test_restart(self):
        s.db("INSERT INTO project(id,busy) VALUES('job',1)")
        s.init()
        self.assertFalse(s.project("job")["busy"])

    @unittest.skipUnless("inside-out" in s.styles(), "local template pack required")
    def test_edit(self):
        uid = self.call("/new", dict(title="Orbit", style="orbit", script="First.")).json["id"]
        self.call("/project/"+uid+"/save", dict(title="Orbit", script="Updated."))
        self.assertEqual(self.call("/state").json["rows"][0]["script"], "Updated.")
        self.assertIn("render again", s.project(uid)["stage"])
