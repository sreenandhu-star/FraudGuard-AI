import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent


class Config:
    BASE_DIR = BASE_DIR
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-insecure-key-change-me")
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", f"sqlite:///{BASE_DIR / 'instance' / 'fraud_detection.db'}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    WTF_CSRF_ENABLED = True

    MODEL_PATH = BASE_DIR / "model" / "fraud_detection_model.pkl"
    REPORT_DIR = BASE_DIR / "reports"
    EVAL_DIR = BASE_DIR / "evaluation"
    FEATURE_ANALYSIS_DIR = BASE_DIR / "feature_analysis"
    INSTANCE_DIR = BASE_DIR / "instance"

    ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@fraudguard.local")
    ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "ChangeMe123!")
    ADMIN_NAME = os.getenv("ADMIN_NAME", "System Administrator")

