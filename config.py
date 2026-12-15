from dataclasses import dataclass
from pathlib import Path
import os
import re
from urllib.parse import urlsplit
from dotenv import load_dotenv

load_dotenv()
ROOT = Path(__file__).parent


@dataclass
class Config:
    data_dir: Path
    database_url: str
    production: bool = False
    cookie_secure: bool = False
    public_url: str = "http://localhost:8010"
    mail_backend: str = "file"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = "Sike Studio <no-reply@sikestudio.me>"
    smtp_tls: bool = True
    resend_api_key: str = ""
    resend_from: str = ""
    setup_key: str = ""
    render_host: str = ""
    reminder_owner_email: str = ""

    @classmethod
    def env(cls):
        data = Path(os.getenv("SIKE_DATA_DIR", str(ROOT / "private"))).resolve()
        production = os.getenv("SIKE_PRODUCTION", "0") == "1"
        url = os.getenv("DATABASE_URL", f"sqlite:///{data}/platform.sqlite3")
        if url.startswith("postgres://"):
            url = "postgresql+psycopg://" + url[len("postgres://"):]
        elif url.startswith("postgresql://"):
            url = "postgresql+psycopg://" + url[len("postgresql://"):]

        return cls(
            data_dir=data,
            database_url=url,
            production=production,
            cookie_secure=os.getenv(
                "SIKE_COOKIE_SECURE", "1" if production else "0"
            ) == "1",
            public_url=os.getenv(
                "PUBLIC_BASE_URL", "http://localhost:8010"
            ).rstrip("/"),
            mail_backend=os.getenv("MAIL_BACKEND", "file"),
            smtp_host=os.getenv("SMTP_HOST", ""),
            smtp_port=int(os.getenv("SMTP_PORT", "587")),
            smtp_user=os.getenv("SMTP_USERNAME", ""),
            smtp_password=os.getenv("SMTP_PASSWORD", ""),
            smtp_from=os.getenv(
                "SMTP_FROM", "Sike Studio <no-reply@sikestudio.me>"
            ),
            smtp_tls=os.getenv("SMTP_STARTTLS", "1") == "1",
            resend_api_key=os.getenv("RESEND_API_KEY", ""),
            resend_from=os.getenv("RESEND_FROM", ""),
            setup_key=os.getenv("SIKE_SETUP_KEY", ""),
            render_host=os.getenv("SIKE_RENDER_HOST", "").strip().lower(),
            reminder_owner_email=os.getenv("SIKE_REMINDER_OWNER_EMAIL", "").strip().lower(),
        )

    def validate(self):
        self.data_dir.mkdir(parents=True, exist_ok=True)

        if self.render_host:
            # Never infer the legacy host from untrusted forwarded headers.
            if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.onrender\.com", self.render_host):
                raise RuntimeError("SIKE_RENDER_HOST must be a single exact *.onrender.com hostname.")
            origin = urlsplit(self.public_url)
            if (origin.scheme != "https" or not origin.hostname or origin.username or origin.password
                    or origin.path or origin.query or origin.fragment or origin.hostname.lower() == self.render_host):
                raise RuntimeError("Canonical redirect requires a distinct HTTPS PUBLIC_BASE_URL origin without a path.")

        if self.mail_backend not in ["smtp", "file", "resend"]:
            raise RuntimeError("MAIL_BACKEND must be smtp, resend, or file")

        if self.mail_backend == "resend":
            if not self.resend_api_key or not self.resend_from:
                raise RuntimeError(
                    "Resend requires RESEND_API_KEY and RESEND_FROM."
                )

        if self.production:
            if not self.cookie_secure or not self.public_url.startswith("https://"):
                raise RuntimeError(
                    "Production requires HTTPS PUBLIC_BASE_URL and secure cookies."
                )
            if self.mail_backend == "smtp" and not self.smtp_host:
                raise RuntimeError("Production requires a configured SMTP host.")
            if self.mail_backend == "resend" and (
                not self.resend_api_key or not self.resend_from
            ):
                raise RuntimeError(
                    "Production requires RESEND_API_KEY and RESEND_FROM."
                )
            if self.mail_backend == "file":
                raise RuntimeError(
                    "File mail is development only; configure SMTP or Resend."
                )
