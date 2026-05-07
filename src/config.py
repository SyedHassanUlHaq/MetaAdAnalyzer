import os
from dotenv import load_dotenv

load_dotenv()


class _Settings:
    # Gemini
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

    # Meta Ads
    META_ACCESS_TOKEN: str = os.getenv("META_ACCESS_TOKEN", "")
    META_AD_ACCOUNT_ID: str = os.getenv("META_AD_ACCOUNT_ID", "")

    def is_configured(self, platform: str) -> bool:
        checks = {
            "meta": bool(self.META_ACCESS_TOKEN and self.META_AD_ACCOUNT_ID),
            "gemini": bool(self.GEMINI_API_KEY),
        }
        return checks.get(platform, False)


settings = _Settings()
