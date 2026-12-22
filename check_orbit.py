"""Exercise the form, background job, full render and playback route."""
import secrets
from prepare import ROOT
import studio

studio.home = ROOT / ".checks" / secrets.token_hex(4)
studio.home.mkdir(parents=True)
studio.init()
client = studio.app.test_client()
base = "http://127.0.0.1:8787"
headers = {"X-Studio":studio.key}
res = client.post("/new",base_url=base,headers=headers,data=dict(
    title="Orbit test", style="orbit",
    script="Imagine Earth with two moons.\nHow would our night sky change?\nWhat would we see?"))
uid = res.json["id"]
print(studio.home / uid,flush=True)
assert client.post("/project/"+uid+"/render",base_url=base,headers=headers).status_code==200
studio.worker.shutdown()
print(studio.project(uid)["stage"])
assert client.get("/media/"+uid+"/movie",base_url=base).status_code==200
