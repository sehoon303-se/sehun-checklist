"""최종 검수용 스크린샷 + 설치 가능성(installability) 점검."""
import datetime
import json
from playwright.sync_api import sync_playwright

URL = "https://sehoon303-se.github.io/sehun-checklist/"
stamp = datetime.datetime.now().strftime("%Y-%m-%d-%H%M%S")
errors = []

with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(
        viewport={"width": 390, "height": 844},
        device_scale_factor=3,
        is_mobile=True,
        has_touch=True,
        user_agent=("Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36"),
    )
    page = ctx.new_page()
    page.on("console", lambda m: errors.append(("console", m.text)) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(("pageerror", str(e))))

    page.goto(URL, wait_until="load")
    page.wait_for_timeout(2500)

    cdp = ctx.new_cdp_session(page)
    manifest = cdp.send("Page.getAppManifest")
    print("MANIFEST URL:", manifest.get("url"))
    print("MANIFEST ERRORS:", manifest.get("errors"))
    try:
        install_errors = cdp.send("Page.getInstallabilityErrors")
        print("INSTALLABILITY ERRORS:", json.dumps(install_errors, ensure_ascii=False))
    except Exception as e:
        print("INSTALLABILITY CHECK UNAVAILABLE:", e)

    # 깨끗한 기본 상태 스크린샷 (설치 안내 펼치지 않음)
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(300)
    shot = f"../../../browser/sehun-checklist-pwa-mobile-390-{stamp}.png"
    page.screenshot(path=shot)
    print("SHOT:", shot)

    # 목록 부분도 한 장
    page.evaluate("window.scrollTo(0, 620)")
    page.wait_for_timeout(400)
    shot2 = f"../../../browser/sehun-checklist-pwa-mobile-list-{stamp}.png"
    page.screenshot(path=shot2)
    print("SHOT2:", shot2)

    browser.close()

print("CONSOLE ERRORS:", errors)
