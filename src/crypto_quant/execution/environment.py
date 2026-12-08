"""Read only allowlisted local Demo configuration names."""
import os


def load_env(path):
    if path.is_file():
        for raw in path.read_text(encoding="utf-8-sig").splitlines():
            if raw.strip() and not raw.lstrip().startswith("#") and "=" in raw:
                key, value = raw.split("=", 1)
                if key.strip() in {"BINANCE_DEMO_API_KEY", "BINANCE_DEMO_API_SECRET",
                                 "BYBIT_DEMO_API_KEY", "BYBIT_DEMO_API_SECRET", "DISCORD_WEBHOOK_URL"}:
                    os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))
