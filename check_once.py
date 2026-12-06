import os
import requests
from playwright.sync_api import sync_playwright

URL = "https://pique.b4a.clinic/clinics/1719/bookings/new/select/date/?date=2026-12-18&i=653692"
DISCORD_WEBHOOK_URL = os.environ["DISCORD_WEBHOOK_URL"]
TARGET_COLS = {1: "12/18(금)", 2: "12/19(토)"}


def is_slot_available(cell):
    text = cell.inner_text().strip()
    if text in ("×", "✕", "✖", "X", "x", "-", "－"):
        return False
    if any(sym in text for sym in ("○", "◯", "◎", "△", "O", "o")):
        return True
    return cell.locator("a, button:not([disabled])").count() > 0


def main():
    found = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        # 일반 윈도우 크롬 브라우저처럼 위장
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 900},
            locale="ja-JP",
        )
        page = context.new_page()
        page.goto(URL, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(5000)  # 페이지 로딩 5초 대기

        print("접속된 실제 URL:", page.url)
        print("페이지 제목:", page.title())

        rows = page.locator("table tbody tr")
        if rows.count() == 0:
            rows = page.locator("table tr")

        if rows.count() == 0:
            print("표(table)를 찾지 못했습니다. 현재 화면 텍스트:")
            print(page.inner_text("body")[:600])
            browser.close()
            return

        for i in range(rows.count()):
            cells = rows.nth(i).locator("th, td")
            if cells.count() < 3:
                continue
            time_label = cells.nth(0).inner_text().strip()
            if ":" not in time_label:
                continue
            for col_idx, date_label in TARGET_COLS.items():
                if is_slot_available(cells.nth(col_idx)):
                    found.append(f"{date_label} {time_label}")

        browser.close()

    if found:
        slots_text = "\n".join(f"- {s}" for s in sorted(found))
        content = f"🚨 **[클라우드 감지] 예약 가능 시간 발견!**\n{slots_text}\n\n👉 예약하기: {URL}"
        requests.post(
            DISCORD_WEBHOOK_URL,
            json={"content": content},
            timeout=10,
        )
        print("알림 전송 완료:", found)
    else:
        print("빈자리 없음 (정상 확인 완료)")


if __name__ == "__main__":
    main()
