from playwright.async_api import async_playwright
from datetime import date


async def crawl_ipo() -> list[dict]:
    """KIND IPO 페이지에서 공모주 정보를 크롤링하여 반환합니다."""
    results = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        # KIND 공모주 청약일정 페이지
        await page.goto("https://kind.krx.co.kr/iporightissue/iposcheduler.do?method=searchIpoSchedulerSub")
        await page.wait_for_load_state("networkidle")

        rows = await page.query_selector_all("table tbody tr")
        for row in rows:
            cells = await row.query_selector_all("td")
            if len(cells) < 5:
                continue

            texts = [await c.inner_text() for c in cells]
            results.append({
                "company_name": texts[0].strip(),
                "market": texts[1].strip(),
                "subscription_start": _parse_date(texts[2].strip()),
                "subscription_end": _parse_date(texts[3].strip()),
                "listing_date": _parse_date(texts[4].strip()),
            })

        await browser.close()

    return results


def _parse_date(text: str) -> date | None:
    try:
        return date.fromisoformat(text.replace(".", "-"))
    except (ValueError, AttributeError):
        return None
