import os


class Settings:
    app_name: str = os.getenv("APP_NAME", "THÚ Y - SPA - GROOMING CÚN MIU")
    app_env: str = os.getenv("APP_ENV", "development")
    secret_key: str = os.getenv("SECRET_KEY", "change-me-vet-app-secret")
    database_url: str = os.getenv("DATABASE_URL", "postgresql+psycopg2://vetapp:vetapp@db:5432/vet_management")
    tz: str = os.getenv("TZ", "Asia/Ho_Chi_Minh")
    default_branch_name: str = os.getenv("DEFAULT_BRANCH_NAME", "CN 326 Tùng Thiện Vương")
    max_upload_mb: int = int(os.getenv("MAX_UPLOAD_MB", "10"))
    seed_bulk_demo: bool = os.getenv("SEED_BULK_DEMO", "1") == "1"
    v2_preferred_nav: bool = os.getenv("V2_PREFERRED_NAV", "1") == "1"
    legacy_inventory_enabled: bool = os.getenv("LEGACY_INVENTORY_ENABLED", "1") == "1"
    legacy_grooming_enabled: bool = os.getenv("LEGACY_GROOMING_ENABLED", "1") == "1"
    legacy_billing_enabled: bool = os.getenv("LEGACY_BILLING_ENABLED", "1") == "1"


settings = Settings()
