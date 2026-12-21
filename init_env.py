from pathlib import Path
import secrets

root = Path(__file__).resolve().parent
config = (root / ".env.example").read_text(encoding="utf-8")
for key in ("MYSQL_PASSWORD", "MYSQL_ROOT_PASSWORD", "DJANGO_SECRET_KEY"):
    config = config.replace(f"{key}=\n", f"{key}={secrets.token_hex(32)}\n")
try:
    with (root / ".env").open("x", encoding="utf-8") as target:
        target.write(config)
except FileExistsError:
    print("Existing .env preserved.")
else:
    print("Created .env. Set the reCAPTCHA keys before signing in.")
