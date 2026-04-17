from typing import Dict, Optional, Tuple
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

from app.core.config import settings
from app.services.captcha_service import BaseCaptchaSolver, build_captcha_solver


class LawyerScraperService:
    def __init__(self, captcha_solver: BaseCaptchaSolver | None = None):
        self.captcha_solver = captcha_solver or build_captcha_solver(settings.captcha_mode)

    def scrape_lawyer_data(self, baro: str, sicil_no: str) -> Dict[str, str]:
        if settings.scraper_mode == "mock":
            return self._mock_result(baro, sicil_no)
        return self._real_scrape(baro, sicil_no)

    def _real_scrape(self, baro: str, sicil_no: str) -> Dict[str, str]:
        debug_info = []

        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=settings.headless,
                slow_mo=100
            )

            context = browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                ),
                viewport={"width": 1366, "height": 768},
                locale="tr-TR"
            )

            page = context.new_page()
            page.set_default_timeout(settings.playwright_timeout_ms)

            intercepted_params = {"value": None}

            def handle_console(msg):
                text = msg.text
                if text.startswith("intercepted-params:"):
                    payload = text.replace("intercepted-params:", "", 1)
                    intercepted_params["value"] = payload

            page.on("console", handle_console)

            try:
                page.add_init_script("""
                console.clear = () => console.log('console.clear blocked');

                const i = setInterval(() => {
                  if (window.turnstile) {
                    clearInterval(i);

                    const originalRender = window.turnstile.render;
                    window.turnstile.render = function(a, b) {
                      const p = {
                        sitekey: b.sitekey,
                        cData: b.cData,
                        chlPageData: b.chlPageData,
                        action: b.action,
                        userAgent: navigator.userAgent
                      };

                      window.__tsParams = p;
                      window.__tsCallback = b.callback;
                      console.log('intercepted-params:' + JSON.stringify(p));

                      return originalRender ? originalRender.apply(this, arguments) : 'foo';
                    };
                  }
                }, 10);
                """)

                page.goto(settings.tbb_search_url, wait_until="load")
                page.wait_for_timeout(7000)

                page_title = page.title()
                debug_info.append(f"title={page_title}")
                debug_info.append(f"url={page.url}")
                debug_info.append(f"frame_count={len(page.frames)}")

                frame_urls = []
                for i, frame in enumerate(page.frames):
                    frame_urls.append(frame.url)
                    debug_info.append(f"frame[{i}]={frame.url}")

                challenge_detected = (
                    "just a moment" in page_title.lower()
                    or any("challenges.cloudflare.com" in frame_url for frame_url in frame_urls)
                )

                ts_params = page.evaluate("window.__tsParams") or None

                if not ts_params and intercepted_params["value"]:
                    try:
                        import json
                        ts_params = json.loads(intercepted_params["value"])
                    except Exception:
                        ts_params = None

                debug_info.append(f"challenge_detected={challenge_detected}")
                debug_info.append(f"ts_params={ts_params}")

                if challenge_detected:
                    captcha_token = self.captcha_solver.solve(page, ts_params=ts_params)
                    debug_info.append("captcha_solved")

                    page.evaluate(
                        """
                        (token) => {
                            document
                                .querySelectorAll('[name="cf-turnstile-response"]')
                                .forEach(el => el.value = token);
                        }
                        """,
                        captcha_token
                    )

                    page.evaluate(
                        """
                        (token) => {
                            if (window.__tsCallback) {
                                window.__tsCallback(token);
                            }
                        }
                        """,
                        captcha_token
                    )

                    page.wait_for_timeout(12000)

                    page_title = page.title()
                    debug_info.append(f"title_after_captcha={page_title}")
                    debug_info.append(f"url_after_captcha={page.url}")
                    debug_info.append(f"frame_count_after_captcha={len(page.frames)}")

                    for i, frame in enumerate(page.frames):
                        debug_info.append(f"frame_after[{i}]={frame.url}")

                target, input_selector = self._find_input_context(page)
                if not target or not input_selector:
                    raise RuntimeError(
                        "Could not find lawyer registration input after captcha/initial load. "
                        + " | ".join(debug_info)
                    )

                debug_info.append(f"input_selector={input_selector}")
                target.locator(input_selector).first.fill(sicil_no)

                select_selector = self._find_select_selector(target)
                if not select_selector:
                    raise RuntimeError(
                        "Could not find bar select. " + " | ".join(debug_info)
                    )

                debug_info.append(f"select_selector={select_selector}")
                target.locator(select_selector).first.select_option(label=baro)

                return {
                    "full_name": "FORM_FILLED_CAPTCHA_SOLVED",
                    "baro_name": baro,
                    "sicil_no": sicil_no,
                    "registration_status": "READY_TO_SUBMIT",
                    "raw_payload": " | ".join(debug_info),
                }

            except PlaywrightTimeoutError as e:
                raise RuntimeError(
                    f"Playwright timeout: {str(e)} | debug={' | '.join(debug_info)}"
                )
            except Exception as e:
                raise RuntimeError(
                    f"Scraper failed: {str(e)} | debug={' | '.join(debug_info)}"
                )
            finally:
                browser.close()

    def _find_input_context(self, page) -> Tuple[Optional[object], Optional[str]]:
        selectors = [
            "input[name='barosicil']",
            "input[name*='sicil']",
            "input[id*='sicil']",
            "input[type='text']",
        ]

        for selector in selectors:
            try:
                if page.locator(selector).count() > 0:
                    return page, selector
            except Exception:
                pass

        for frame in page.frames:
            for selector in selectors:
                try:
                    if frame.locator(selector).count() > 0:
                        return frame, selector
                except Exception:
                    pass

        return None, None

    def _find_select_selector(self, target) -> Optional[str]:
        selectors = ["select[name*='baro']", "select"]

        for selector in selectors:
            try:
                if target.locator(selector).count() > 0:
                    return selector
            except Exception:
                pass

        return None

    def _mock_result(self, baro: str, sicil_no: str) -> Dict[str, str]:
        return {
            "full_name": "Ahmet Yılmaz",
            "baro_name": baro,
            "sicil_no": sicil_no,
            "registration_status": "Aktif",
            "raw_payload": "mock",
        }