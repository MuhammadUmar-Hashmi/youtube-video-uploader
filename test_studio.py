import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
import studio as s
import youtube


class Studio(unittest.TestCase):
    def test_caption_preflight(self):
        from quality import validate_timing
        words = [dict(s=.1,e=.4,line=0),dict(s=.55,e=.8,line=1)]
        validate_timing(["One","Two"],words,1)
        with self.assertRaises(ValueError):
            validate_timing(["One","Two"],words[:1],1)
        with self.assertRaises(ValueError):
            validate_timing(["One","Two"],words,.4)

    @unittest.skipUnless("tall-tale" in s.styles(), "template pack needed")
    def test_fiction(self):
        import json
        for part in (1,2):
            uid=self.call("/new",dict(title="Chess",style=f"mystery-{part}")).json["id"]
            folder=s.home/uid
            self.assertEqual(json.loads((folder/"script.json").read_text())["part"],part)
            self.assertIn("rookBot",(folder/"src/shots.js").read_text(encoding="utf8"))
            row = self.call("/state").json["rows"][0]
            self.call("/project/"+uid+"/save",dict(title="Test",script="Incomplete"),400)
            self.call("/project/"+uid+"/save",dict(title="Test",script=row["script"],voice="am_puck"))
            saved = self.call("/state").json["rows"][0]
            self.assertEqual(saved["voice"],"am_puck")
            self.assertEqual(saved["shots"],row["shots"])

    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        old = s.home
        self.addCleanup(setattr, s, "home", old)
        s.home = Path(d.name)
        s.init()
        self.c = s.app.test_client()

    def call(self, path, data=None, code=200):
        if (s.home/"account.json").exists(): s.channels.migrate(s.home,s.db)
        res = self.c.open(path, base_url="http://127.0.0.1:8787",
                          method="GET" if data is None else "POST",
                          headers={"X-Studio": s.key,"X-Channel":s.account().get("id","")}, data=data)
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
            for mode,when in [("private",""), ("schedule","2030-01-01T00:00:00Z"),("public","")]:
                youtube.upload(s.home, "clip", dict(title="One", owner="demo", description="",
                    publish=when, visibility=mode, kids=False, synthetic=True), print)
                status = insert.call_args.kwargs["body"]["status"]
                self.assertEqual(status["privacyStatus"], "private" if when else mode)
                self.assertEqual(status.get("publishAt",""), when)

    def test_restart(self):
        s.db("INSERT INTO project(id,busy) VALUES('job',1)")
        s.init()
        self.assertFalse(s.project("job")["busy"])

    def test_private_pipeline(self):
        (s.home/"account.json").write_text('{"id":"demo","title":"channel","token":{}}')
        s.db("INSERT INTO project(id,style) VALUES('sample','deep-dive')")
        data = dict(title="Episode", approved="yes",owner="demo")
        path = "/project/sample/pipeline"
        self.call(path, dict(data,visibility="public"),400)
        with patch.object(s.worker,"submit") as queue:
            self.call(path,data)
            self.call(path,data,400)
        with patch.object(s,"render") as render, patch.object(youtube,"upload",return_value=("new",None)) as upload:
            s.work(*queue.call_args.args[1:])
            render.assert_called_once()
            self.assertEqual(upload.call_args.args[2]["visibility"],"private")
        self.assertEqual(s.project("sample")["video"],"new")

    def test_edit_existing(self):
        import json
        (s.home/"account.json").write_text(json.dumps(dict(id="demo",title="test",token=dict(scopes=[youtube.EDIT]))))
        s.db("INSERT INTO project(id,title,style,owner,video) VALUES('sample','Old','mp4','demo','abc')")
        api = MagicMock()
        video = dict(snippet=dict(channelId="demo",title="Old",categoryId="27",tags=["keep"]),status=dict(privacyStatus="private",embeddable=True))
        api.videos.return_value.list.return_value.execute.return_value = {"items":[video]}
        data = dict(title="New",description="Revised",approved="yes",owner="demo",visibility="public")
        with patch.object(youtube,"service",return_value=api),patch.object(youtube,"Credentials"):
            self.call("/project/sample/edit",dict(data,owner="other"),400)
            self.call("/project/sample/edit",data)
            body=api.videos.return_value.update.call_args.kwargs["body"]
            self.assertEqual(body["status"],dict(privacyStatus="public",embeddable=True))
            self.assertEqual(body["snippet"]["tags"],["keep"])
            self.assertEqual(body["snippet"]["description"],"Revised")
            self.assertEqual(body["snippet"]["title"],"New")
            self.assertEqual(s.project("sample")["video"],"abc")

    @unittest.skipUnless("inside-out" in s.styles(), "local template pack required")
    def test_edit(self):
        uid = self.call("/new", dict(title="Orbit", style="orbit", script="First.")).json["id"]
        self.call("/project/"+uid+"/save", dict(title="Orbit", script="Updated."))
        self.assertEqual(self.call("/state").json["rows"][0]["script"], "Updated.")
        self.assertIn("render again", s.project(uid)["stage"])

    def test_channels(self):
        for i in ("one","two","three"):
            s.channels.install(s.home,s.db,dict(id=i,title=i,token={"secret":"hidden"}))
            self.call("/new",dict(title=i,style="mp4",file=(io.BytesIO(b"0000ftypisom"),"x.mp4")))
            state=self.call("/state").json
            self.assertEqual([r["title"] for r in state["rows"]],[i])
            self.assertNotIn("secret",str(state))
        self.assertEqual(len(state["channels"]),3)
        uid=state["rows"][0]["id"]
        self.call("/account/settings",dict(brand="My channel",footer="hello",voice="am_puck",category="28"))
        self.call("/account/switch",dict(id="one"))
        self.assertEqual(s.account()["brand"],"")
        self.call("/media/"+uid+"/movie",code=404)
        self.call("/project/"+uid+"/save",dict(title="No"),404)
        stale=self.c.post("/account/disconnect",base_url="http://127.0.0.1:8787",headers={"X-Studio":s.key,"X-Channel":"three"})
        self.assertEqual(stale.status_code,400)
        self.call("/account/disconnect",{})
        self.assertEqual(len(self.call("/state").json["channels"]),2)
        self.call("/account/switch",dict(id="three"))
        self.assertEqual(s.account()["brand"],"My channel")
        self.assertEqual(self.call("/state").json["rows"][0]["id"],uid)

    @unittest.skipUnless("tall-tale" in s.styles(),"pack required")
    def test_engineering_mix(self):
        import wave
        uid=self.call("/new",dict(title="Road",style="concrete")).json["id"]
        row=self.call("/state").json["rows"][0]
        self.assertEqual(len(row["shots"]),18)
        path="/project/"+uid+"/save"
        data=dict(title="Road",musicLevel="-28",fxLevel="-25",cues="2,0,1,-3")
        self.call(path,data,400)
        buf=io.BytesIO()
        with wave.open(buf,"wb") as wav:
            wav.setparams((1,2,24000,0,"NONE","NONE"))
            wav.writeframes(bytes(48000))
        tracks={"track_"+k:(io.BytesIO(buf.getvalue()),"clip.wav") for k in ("voice","music","effects")}
        self.call(path,dict(data,**tracks))
        self.assertEqual(self.call("/state").json["rows"][0]["mix"]["effects"],-25)
        self.call(path,dict(data,script=row["script"]+" updated"),400)
        self.call(path,dict(data,cues="2,1,0,5"),400)
