import time
import requests

from app.core.config import settings


class BaseCaptchaSolver:
    def solve(self, page, ts_params: dict | None = None) -> str:
        raise NotImplementedError


class MockCaptchaSolver(BaseCaptchaSolver):
    def solve(self, page, ts_params: dict | None = None) -> str:
        return "mock-captcha-token"


class ManualCaptchaSolver(BaseCaptchaSolver):
    def solve(self, page, ts_params: dict | None = None) -> str:
        raise NotImplementedError(
            "Manual captcha solving is not supported inside the worker container."
        )


class TwoCaptchaSolver(BaseCaptchaSolver):
    def __init__(self, api_key: str):
        self.api_key = api_key

    def solve(self, page, ts_params: dict | None = None) -> str:
        ts_params = ts_params or {}

        challenge_frame = None
        for frame in page.frames:
            if "challenges.cloudflare.com" in frame.url:
                challenge_frame = frame
                break

        sitekey = ts_params.get("sitekey")
        action = ts_params.get("action")
        cdata = ts_params.get("cData")
        pagedata = ts_params.get("chlPageData")

        if not sitekey and challenge_frame:
            parts = challenge_frame.url.split("/")
            for part in parts:
                if part.startswith("0x"):
                    sitekey = part
                    break

        if not sitekey:
            raise Exception("Sitekey bulunamadı (Cloudflare Turnstile)")

        payload = {
            "key": self.api_key,
            "method": "turnstile",
            "sitekey": sitekey,
            "pageurl": page.url,
            "json": 1,
            "userAgent": page.evaluate("navigator.userAgent"),
        }

        # Cloudflare Challenge page için bunlar önemli
        if action:
            payload["action"] = action
        if cdata:
            payload["data"] = cdata
        if pagedata:
            payload["pagedata"] = pagedata

        create_resp = requests.post(
            "https://2captcha.com/in.php",
            data=payload,
            timeout=60,
        ).json()

        if create_resp.get("status") != 1:
            raise Exception(f"2Captcha create error: {create_resp}")

        captcha_id = create_resp["request"]

        for _ in range(24):
            time.sleep(5)

            result_resp = requests.get(
                "https://2captcha.com/res.php",
                params={
                    "key": self.api_key,
                    "action": "get",
                    "id": captcha_id,
                    "json": 1,
                },
                timeout=60,
            ).json()

            if result_resp.get("status") == 1:
                return result_resp["request"]

            if result_resp.get("request") not in ["CAPCHA_NOT_READY", "CAPTCHA_NOT_READY"]:
                raise Exception(f"2Captcha result error: {result_resp}")

        raise Exception("Captcha çözümü zaman aşımına uğradı")


def build_captcha_solver(mode: str) -> BaseCaptchaSolver:
    if mode == "mock":
        return MockCaptchaSolver()
    if mode == "manual":
        return ManualCaptchaSolver()
    if mode == "2captcha":
        if not settings.twocaptcha_api_key:
            raise ValueError("TWOCAPTCHA_API_KEY eksik")
        return TwoCaptchaSolver(settings.twocaptcha_api_key)

    raise ValueError(f"Unsupported CAPTCHA_MODE: {mode}")