"""Environment configuration — no hardcoded credentials."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

_PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
load_dotenv(os.path.join(_PROJECT_ROOT, ".env"), override=True)

QBO_API_BASE = "https://quickbooks.api.intuit.com/v3/company"
QBO_TOKEN_URL = "https://oauth.platform.intuit.com/oauth2/v1/tokens/bearer"


@dataclass(frozen=True)
class Settings:
    bp_license_key: str
    bp_api_url: str
    bp_webhook_url: str
    webhook_target: str
    qb_client_id: str
    qb_client_secret: str
    qb_access_token: str
    qb_refresh_token: str
    qb_realm_id: str
    qb_company_name: str
    qb_company_address: str
    qb_webhook_verifier_token: str
    host: str
    port: int
    skip_signature_verify: bool
    use_mock_api: bool
    failed_queue_dir: str


def get_settings() -> Settings:
    root = _PROJECT_ROOT
    return Settings(
        bp_license_key=os.getenv("BP_LICENSE_KEY", "").strip(),
        bp_api_url=os.getenv(
            "BP_API_URL", "https://branchlesspay.com/api/v1/anchor"
        ).rstrip("/"),
        bp_webhook_url=os.getenv(
            "BP_WEBHOOK_URL", "https://branchlesspay.com/api/v1/webhook/quickbooks"
        ).rstrip("/"),
        webhook_target=os.getenv("WEBHOOK_TARGET", "local").strip().lower(),
        qb_client_id=os.getenv("QB_CLIENT_ID", "").strip(),
        qb_client_secret=os.getenv("QB_CLIENT_SECRET", "").strip(),
        qb_access_token=os.getenv("QB_ACCESS_TOKEN", "").strip(),
        qb_refresh_token=os.getenv("QB_REFRESH_TOKEN", "").strip(),
        qb_realm_id=os.getenv("QB_REALM_ID", "").strip(),
        qb_company_name=os.getenv("QB_COMPANY_NAME", "").strip(),
        qb_company_address=os.getenv("QB_COMPANY_ADDRESS", "").strip(),
        qb_webhook_verifier_token=os.getenv("QB_WEBHOOK_VERIFIER_TOKEN", "").strip(),
        host=os.getenv("HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", "8080")),
        skip_signature_verify=os.getenv("QB_SKIP_SIGNATURE_VERIFY", "0").strip()
        in ("1", "true", "yes"),
        use_mock_api=os.getenv("QB_USE_MOCK_API", "1").strip()
        in ("1", "true", "yes"),
        failed_queue_dir=os.getenv(
            "FAILED_QUEUE_DIR", os.path.join(root, "data", "failed_queue")
        ),
    )
