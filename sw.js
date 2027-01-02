/* 실행체크리스트 체크 - Service Worker
 * 전략: network-first (온라인이면 항상 최신, 오프라인이면 캐시)
 * v5: 알림(notificationclick) 지원 추가
 * v6: 곡괭이 상점 4선 섹션 추가
 * v7: 2026-12-19 토요일 경기 분석 일정 시드 추가
 * v8/v9: 파손폰 창원 상남동 매도 섹션 추가
 * v10: 2027-01-01 경륜 1일차 섹션·날짜별 시드 추가
 * v11: 2027-01-01 경륜 섹션을 22경주 전체 표(② 유형 규칙)로 교체, 날짜별 시드도 22경주로 교체
 */
const CACHE = "sehun-checklist-v13";
const PRECACHE = [
  "./",
  "./index.html",
  "./manifest.json",
  "./icon-192.png",
  "./icon-512.png",
  "./d1check-summary.pdf"
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE).then((cache) => cache.addAll(PRECACHE)).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

/* 알림을 누르면 앱 창을 열거나 이미 열린 창으로 포커스 */
self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const target = (event.notification.data && event.notification.data.url) || "./";
  event.waitUntil(
    (async () => {
      const all = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
      for (const client of all) {
        if (client.url && client.url.indexOf(self.registration.scope) === 0) {
          try { await client.focus(); } catch (e) {}
          if (typeof client.navigate === "function") {
            try { await client.navigate(target); } catch (e) {}
          }
          return;
        }
      }
      if (self.clients.openWindow) {
        await self.clients.openWindow(target);
      }
    })()
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;

  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  event.respondWith(
    fetch(req)
      .then((res) => {
        if (res && res.ok && res.type === "basic") {
          const copy = res.clone();
          caches.open(CACHE).then((cache) => cache.put(req, copy)).catch(() => {});
        }
        return res;
      })
      .catch(async () => {
        const cached = await caches.match(req);
        if (cached) return cached;
        if (req.mode === "navigate") {
          const shell = await caches.match("./index.html");
          if (shell) return shell;
        }
        return Response.error();
      })
  );
});
