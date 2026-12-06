"""Real Chromium browser smoke for dynamic and offline read-only modes.

Install playwright and chromium, or use Playwright's downloaded Chromium.
"""
import os
from pathlib import Path
from subprocess import Popen, DEVNULL
import sys
import time
from urllib.request import urlopen

from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]


def await_ready(url):
    for _ in range(80):
        try:
            with urlopen(url, timeout=.3) as r:
                if r.status==200:return
        except OSError:
            time.sleep(.2)
    raise RuntimeError("dashboard unavailable")


def main():
    # Servers are loopback-only and ephemeral.
    live=Popen([sys.executable,"-m","recoverytwin","serve","--port","18180"],cwd=ROOT,stdout=DEVNULL,stderr=DEVNULL)
    static=Popen([sys.executable,"-m","http.server","18181","--bind","127.0.0.1"],cwd=ROOT/"site",stdout=DEVNULL,stderr=DEVNULL)
    try:
        await_ready("http://127.0.0.1:18180/api/health")
        await_ready("http://127.0.0.1:18181/")
        with sync_playwright() as p:
            args={"headless":True,"args":["--no-sandbox"]}
            if os.getenv("CHROMIUM_PATH"):
                args["executable_path"]=os.environ["CHROMIUM_PATH"]
            browser=p.chromium.launch(**args)
            for port,is_live in [(18180,True),(18181,False)]:
                page=browser.new_page(viewport={"width":1366,"height":900})
                errors=[]
                page.on("pageerror",lambda exc:errors.append(str(exc)))
                page.goto(f"http://127.0.0.1:{port}/")
                page.get_by_text("Evaluation complete",exact=False).wait_for()
                assert page.locator("#recommended").inner_text()=="Cap connection pools"
                page.get_by_role("button",name="Reset consumer offsets",exact=False).click()
                assert page.locator("#gate").inner_text().startswith("Blocked")
                assert page.locator("#execute").is_disabled()
                page.get_by_role("button",name="Kafka consumer lag",exact=False).click()
                page.get_by_text("Evaluation complete",exact=False).wait_for()
                assert page.locator("#recommended").inner_text()=="Scale consumers to four"
                page.select_option("#metric","latency_ms")
                assert page.locator("#chart polyline").count()==2
                if is_live:
                    page.locator("#execute").click()
                    page.get_by_text("Simulated recovery verified",exact=False).wait_for()
                    assert page.locator("#execute").is_disabled()
                    assert "approval" in page.locator("#trace").text_content()
                else:
                    assert page.locator("#execute").is_disabled()
                page.set_viewport_size({"width":390,"height":844})
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                assert not errors,errors
                page.close()
            browser.close()
        print("Browser verified: live API and static demo; blocked plan; approved simulation; mobile layout.")
    finally:
        for server in (live,static):
            server.terminate()
            try: server.wait(timeout=5)
            except Exception: server.kill()


if __name__=="__main__": main()
