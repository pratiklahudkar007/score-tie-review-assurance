"""Optional real browser QA: start uvicorn app:app --port 8768 first."""
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
def main():
    with sync_playwright() as p:
        b=p.chromium.launch()
        page=b.new_page(viewport={"width":1440,"height":1000})
        page.goto("http://127.0.0.1:8768/")
        expect(page.locator("#export")).to_be_enabled()
        expect(page.locator("#hist .bar").first).to_be_visible()
        page.screenshot(path=str(Path(__file__).with_name("application-desktop.png")),full_page=True)
        page.select_option("#scenario","unknown_inventory");page.click("#load")
        expect(page.locator("#status")).to_contain_text("HOLD")
        with page.expect_download() as dl:page.click("#export")
        assert dl.value.suggested_filename=="cutoff-evidence.csv"
        m=b.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True)
        m.goto("http://127.0.0.1:8768/");expect(m.locator("#export")).to_be_enabled()
        assert m.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
        m.screenshot(path=str(Path(__file__).with_name("application-mobile.png")),full_page=True)
        b.close()
if __name__=="__main__":main()
