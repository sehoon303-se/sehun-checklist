"""라이브 PWA 검증: 콘솔 에러, 상호작용, 오프라인, 모바일 스크린샷."""
import datetime
import sys
from playwright.sync_api import sync_playwright

URL = "https://sehoon303-se.github.io/sehun-checklist/"
stamp = datetime.datetime.now().strftime("%Y-%m-%d-%H%M%S")
errors = []
console_all = []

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
    page.on("console", lambda m: (console_all.append((m.type, m.text)),
                                  errors.append(("console", m.text)) if m.type == "error" else None))
    page.on("pageerror", lambda e: errors.append(("pageerror", str(e))))
    page.on("requestfailed", lambda r: console_all.append(("requestfailed", r.url + " " + str(r.failure))))

    page.goto(URL, wait_until="load")
    page.wait_for_timeout(2500)

    print("TITLE:", page.title())
    print("COUNT:", page.inner_text("#countText"))
    print("ITEMS:", page.locator(".item").count())
    print("PROMPT LINKS:", page.locator('a[href^="prompt:"]').count())

    sw = page.evaluate("""async () => {
      const regs = await navigator.serviceWorker.getRegistrations();
      return regs.map(r => ({scope: r.scope, active: r.active ? r.active.state : null}));
    }""")
    print("SW:", sw)

    # 1) 항목 클릭 → 상세 펼침
    first_body = page.locator(".item .item-body").first
    first_body.click()
    page.wait_for_timeout(300)
    print("DETAIL OPEN:", page.locator(".detail-box.open").count(),
          "| TITLE:", page.locator(".item .item-title").first.inner_text())

    # 2) 체크박스 → 카운트 증가
    page.locator(".item .check-hit").first.click()
    page.wait_for_timeout(300)
    print("COUNT AFTER CHECK:", page.inner_text("#countText"),
          "| checked boxes:", page.locator(".check-hit[aria-checked=true]").count())

    # 3) 새로고침 후 저장 유지(localStorage)
    page.reload(wait_until="load")
    page.wait_for_timeout(1500)
    print("COUNT AFTER RELOAD:", page.inner_text("#countText"))

    # 4) 직접 추가 → 삭제
    page.fill("#newTitle", "검증용 임시 항목")
    page.click("#addBtn")
    page.wait_for_timeout(300)
    custom = page.locator(".item").filter(has_text="검증용 임시 항목")
    print("CUSTOM ADDED:", custom.count(), "| COUNT:", page.inner_text("#countText"))
    custom.first.locator(".del-btn").click()
    page.wait_for_timeout(300)
    print("CUSTOM AFTER DELETE:", page.locator(".item").filter(has_text="검증용 임시 항목").count(),
          "| COUNT:", page.inner_text("#countText"))

    # 5) 필터
    page.click('.filter-btn[data-filter="done"]')
    page.wait_for_timeout(200)
    done_items = page.locator(".item").count()
    page.click('.filter-btn[data-filter="all"]')
    page.wait_for_timeout(200)
    print("FILTER done items:", done_items, "| back to all:", page.locator(".item").count())

    # 6) 설치 안내 배너 (beforeinstallprompt 미지원 시 설명 펼침)
    print("INSTALL CARD VISIBLE:", page.locator("#installCard").is_visible())
    page.click("#installBtn")
    page.wait_for_timeout(400)
    print("HELP OPEN:", page.locator("#installHelp.open").count(),
          "|", page.inner_text("#installHelp").replace("\n", " ")[:120])

    # 7) 체크 해제 후 스크린샷용 상태 정리
    page.click('.filter-btn[data-filter="all"]')
    page.wait_for_timeout(200)
    page.locator(".item .check-hit").first.click()
    page.wait_for_timeout(300)
    print("COUNT RESET:", page.inner_text("#countText"))

    shot1 = f"../../../browser/sehun-checklist-mobile-top-{stamp}.png"
    page.screenshot(path=shot1)
    print("SHOT1:", shot1)

    # 상세 펼친 모습
    page.locator(".item .item-body").first.click()
    page.wait_for_timeout(300)
    page.locator(".item").first.scroll_into_view_if_needed()
    shot2 = f"../../../browser/sehun-checklist-mobile-detail-{stamp}.png"
    page.screenshot(path=shot2)
    print("SHOT2:", shot2)

    # 8) 오프라인 로드 (SW 캐시)
    page.locator(".item .item-body").first.click()
    ctx.set_offline(True)
    try:
        page.reload(wait_until="load", timeout=15000)
        page.wait_for_timeout(800)
        print("OFFLINE TITLE:", page.title(), "| ITEMS:", page.locator(".item").count(),
              "| COUNT:", page.inner_text("#countText"))
        shot3 = f"../../../browser/sehun-checklist-mobile-offline-{stamp}.png"
        page.screenshot(path=shot3)
        print("SHOT3:", shot3)
    except Exception as e:
        print("OFFLINE FAILED:", e)
    ctx.set_offline(False)

    browser.close()

print("CONSOLE ERROR COUNT:", len(errors))
for e in errors[:20]:
    print("  ERR:", e)
print("CONSOLE TOTAL:", len(console_all))
for c in console_all[:20]:
    print("  MSG:", c[0], "|", c[1][:160])

if errors:
    sys.exit(2)
