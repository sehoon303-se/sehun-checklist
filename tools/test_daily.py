"""로컬( http://127.0.0.1:8765/ ) 테스트: 날짜별 할 일 + 알림 동작 검증.
사용: python3 tools/test_daily.py
"""
import datetime
import http.server
import json
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8782
URL = f"http://127.0.0.1:{PORT}/"
SHOT_DIR = os.path.join(ROOT, "screenshots")
os.makedirs(SHOT_DIR, exist_ok=True)
stamp = datetime.datetime.now().strftime("%Y-%m-%d-%H%M%S")
errors = []
results = []


def log(k, v):
    print(f"{k}: {v}")
    results.append((k, v))


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def log_message(self, *a):
        pass


httpd = socketserver.TCPServer(("127.0.0.1", PORT), Handler)
threading.Thread(target=httpd.serve_forever, daemon=True).start()

TODAY = datetime.date.today().isoformat()

with sync_playwright() as p:
    browser = p.chromium.launch(channel="chromium")
    ctx = browser.new_context(
        viewport={"width": 390, "height": 844},
        device_scale_factor=2,
        is_mobile=True,
        has_touch=True,
        permissions=["notifications"],
        user_agent=("Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36"),
    )
    page = ctx.new_page()
    page.on("console", lambda m: errors.append(("console", m.text)) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(("pageerror", str(e))))
    page.on("response", lambda r: errors.append(("404", r.url)) if r.status == 404 else None)

    page.goto(URL, wait_until="load")
    page.wait_for_timeout(1200)

    log("TITLE", page.title())
    log("DATE INPUT (기본값)", page.input_value("#dailyDateInput"))
    log("DATE LABEL", page.inner_text("#dailyDateLabel"))
    log("NOTIF STATUS", page.inner_text("#notifStatus"))
    log("CHIPS", page.locator(".day-chip").count())
    log("CHIP ACTIVE", page.locator(".day-chip.active").get_attribute("data-date"))
    log("EMPTY STATE", page.locator(".daily-empty").count())

    # 1) 할 일 추가 (시각 포함)
    page.fill("#dailyTitle", "검증용 오늘 할 일")
    page.fill("#dailyTime", "21:30")
    page.click("#dailyAddBtn")
    page.wait_for_timeout(300)
    log("ADDED ITEM COUNT", page.locator("#dailyList .d-item").count())
    log("ITEM TITLE", page.inner_text("#dailyList .item-title"))
    log("TIME BADGE", page.inner_text("#dailyList .time-badge"))
    log("BADGE", page.inner_text("#dailyBadge"))
    log("LS KEY EXISTS", page.evaluate("localStorage.getItem('daily_todos_%s') !== null" % TODAY))
    log("LS VALUE", page.evaluate("localStorage.getItem('daily_todos_%s')" % TODAY))

    # 2) 새로고침 후 유지
    page.reload(wait_until="load")
    page.wait_for_timeout(900)
    log("AFTER RELOAD TITLE", page.inner_text("#dailyList .item-title"))
    log("AFTER RELOAD TIME", page.inner_text("#dailyList .time-badge"))
    log("AFTER RELOAD CHIP BADGE", page.locator(".day-chip.active .dc-badge").inner_text())

    # 3) 완료 체크 + 진행률
    page.locator("#dailyList .check-hit").first.click()
    page.wait_for_timeout(300)
    log("DONE CLASS", page.locator("#dailyList .d-item.done").count())
    log("BADGE AFTER DONE", page.inner_text("#dailyBadge"))
    log("PROGRESS WIDTH", page.evaluate("document.getElementById('dailyProgressFill').style.width"))
    log("LABEL AFTER DONE", page.inner_text("#dailyDateLabel"))

    # 4) 날짜 이동: 내일 → 추가 → 오늘로 복귀
    page.click('.jump-btn[data-jump="1"]')
    page.wait_for_timeout(250)
    log("TOMORROW LABEL", page.inner_text("#dailyDateLabel"))
    log("TOMORROW EMPTY", page.locator(".daily-empty").count())
    page.fill("#dailyTitle", "내일 할 일")
    page.click("#dailyAddBtn")
    page.wait_for_timeout(250)
    log("TOMORROW ITEM", page.inner_text("#dailyList .item-title"))
    page.click('.jump-btn[data-jump="0"]')
    page.wait_for_timeout(250)
    log("BACK TO TODAY ITEMS", page.locator("#dailyList .d-item").count())
    tomorrow = (datetime.date.today() + datetime.timedelta(days=1)).isoformat()
    log("TOMORROW LS", page.evaluate("localStorage.getItem('daily_todos_%s')" % tomorrow))
    log("TOMORROW CHIP BADGE", page.locator('.day-chip[data-date="%s"] .dc-badge' % tomorrow).count())

    # 5) 알림 테스트 버튼 → 인앱 배너
    page.click("#notifTestBtn")
    page.wait_for_timeout(500)
    log("BANNER SHOWN", page.locator("#notifBanner.show").count())
    log("BANNER TEXT", page.inner_text("#notifBanner").replace("\n", " | "))
    page.screenshot(path=os.path.join(SHOT_DIR, f"mobile-banner-{stamp}.png"))
    page.click("#notifBanner .nb-btn")
    page.wait_for_timeout(500)
    log("BANNER CLOSED", page.locator("#notifBanner.show").count())

    # 6) 예약 시각 알림: 지난 시각·미완료·미통지 항목을 심고 새로고침
    past = (datetime.datetime.now() - datetime.timedelta(minutes=2)).strftime("%H:%M")
    page.evaluate(
        """(args) => {
            const [date, time] = args;
            const key = 'daily_todos_' + date;
            const list = JSON.parse(localStorage.getItem(key) || '[]');
            list.push({id: 'dt_due_test', title: '예약 알림 검증 항목', time: time, done: false, notifiedAt: null, createdAt: new Date().toISOString()});
            localStorage.setItem(key, JSON.stringify(list));
        }""",
        [TODAY, past],
    )
    page.reload(wait_until="load")
    page.wait_for_timeout(4200)
    log("DUE BANNER SHOWN", page.locator("#notifBanner.show").count())
    log("DUE BANNER TEXT", page.inner_text("#notifBanner").replace("\n", " | "))
    log("DUE NOTIFIED SAVED", "dt_due_test" in page.evaluate("localStorage.getItem('daily_todos_%s')" % TODAY))
    page.screenshot(path=os.path.join(SHOT_DIR, f"mobile-alert-{stamp}.png"))

    # 배너 '완료 처리' → 항목 완료
    if page.locator("#notifBanner .nb-btn").count():
        page.click("#notifBanner .nb-btn")
        page.wait_for_timeout(400)
    log("DUE ITEM DONE", page.evaluate(
        "JSON.parse(localStorage.getItem('daily_todos_%s')).find(x=>x.id==='dt_due_test').done" % TODAY))

    # 7) 중복 알림 방지: 다시 새로고침해도 배너가 뜨지 않아야 함
    page.reload(wait_until="load")
    page.wait_for_timeout(4200)
    log("NO REPEAT BANNER", page.locator("#notifBanner.show").count())

    # 8) 가로 스크롤 없음 (390px)
    overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
    log("H-OVERFLOW 390", overflow)
    log("BODY SCROLL WIDTH", page.evaluate("document.documentElement.scrollWidth"))

    # 9) 기존 기능 보존 확인
    log("ROADMAP COUNT", page.inner_text("#countText"))
    log("ROADMAP ITEMS", page.locator("#sections .item").count())
    log("CUSTOM BOX", page.locator("#newTitle").count())

    # 스크린샷: 상단(날짜 카드) / 날짜 카드 전체
    page.evaluate("window.scrollTo(0,0)")
    page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(SHOT_DIR, f"mobile-390-top-{stamp}.png"))
    page.locator("#dailyCard").scroll_into_view_if_needed()
    page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(SHOT_DIR, f"mobile-390-daily-{stamp}.png"))

    # 10) 320px 좁은 화면 오버플로 확인
    page.set_viewport_size({"width": 320, "height": 720})
    page.wait_for_timeout(400)
    log("H-OVERFLOW 320", page.evaluate("document.documentElement.scrollWidth - window.innerWidth"))

    browser.close()

    # 데스크톱 뷰포트
    browser2 = p.chromium.launch(channel="chromium")
    ctx2 = browser2.new_context(viewport={"width": 1280, "height": 900}, permissions=["notifications"])
    page2 = ctx2.new_page()
    page2.on("console", lambda m: errors.append(("console", m.text)) if m.type == "error" else None)
    page2.on("pageerror", lambda e: errors.append(("pageerror", str(e))))
    page2.goto(URL, wait_until="load")
    page2.wait_for_timeout(1500)
    log("DESKTOP STATUS", page2.inner_text("#notifStatus"))
    page2.screenshot(path=os.path.join(SHOT_DIR, f"desktop-1280-top-{stamp}.png"))
    browser2.close()

httpd.shutdown()
print("CONSOLE ERRORS:", len(errors))
for e in errors[:20]:
    print("  ERR:", e)
print("SHOT STAMP:", stamp)
