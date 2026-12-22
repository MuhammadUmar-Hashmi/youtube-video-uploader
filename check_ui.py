"""Optional local integration check. Requires Playwright and installed Chrome."""
from threading import Thread
import secrets
import sys
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server
import studio

studio.home = studio.ROOT / ".checks" / secrets.token_hex(4)
studio.home.mkdir(parents=True)
studio.init()
server = make_server("127.0.0.1",0,studio.app,threaded=True)
studio.app.config["STUDIO_HOST"] = "127.0.0.1:"+str(server.server_port)
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    chrome = pw.chromium.launch(channel="chrome")
    page = chrome.new_page(viewport={"width":1200,"height":800})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto("http://"+studio.app.config["STUDIO_HOST"])
    page.click("#start")
    page.fill("#project [name=title]", "What if Earth had two moons?")
    page.select_option("#style","mp4")
    page.set_input_files("input[type=file]",sys.argv[1])
    page.click("#project .primary")
    page.locator("video").evaluate("(v)=>v.readyState>=2 || new Promise(resolve=>v.onloadeddata=()=>resolve(true))")
    page.fill("textarea[name=description]", "A studio test.")
    page.click("button[value=save]")
    page.wait_for_selector("#toast")
    page.reload()
    page.wait_for_selector("#editor")
    assert page.input_value("textarea[name=description]") == "A studio test."
    page.click("#upload")
    page.wait_for_selector("#login[open]")
    page.click("#login .close")
    page.locator("video").evaluate("(v)=>v.readyState>=2 || new Promise(resolve=>v.onloadeddata=()=>resolve(true))")
    page.locator("video").evaluate("(v)=>{v.currentTime=1.5}")
    page.locator("video").evaluate("(v)=>!v.seeking || new Promise(resolve=>v.onseeked=()=>resolve(true))")
    page.screenshot(path=str(studio.ROOT / ".checks/desktop.png"))
    page.set_viewport_size({"width":390,"height":850})
    assert page.evaluate("document.body.scrollWidth<=390")
    assert not errors, errors
    chrome.close()
server.shutdown()
print("UI passed")
