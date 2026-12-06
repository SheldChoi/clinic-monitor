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
        page = browser.new_page()
        page.goto(URL, wait_until="networkidle", timeout=30000)
        page.wait_for_selector("text=10:30", timeout=15000)

        rows = page.locator("table tbody tr")
        if rows.count() == 0:
            rows = page.locator("table tr")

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
