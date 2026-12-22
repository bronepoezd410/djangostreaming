"""Local StreamKipu setup and data transfer. Python 3.11+, Docker Compose v2."""
import argparse
import csv
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import time
from urllib.request import build_opener, ProxyHandler
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
MEDIA = ROOT / "StreamingCepu/media"
CLIP = MEDIA / "films/videos/streamkipu-demo.mp4"
USERS = ROOT / "StreamKipu-users.csv"
ENV = ROOT / ".env"
COMPOSE = ["docker", "compose", "-f", "docker-compose.yml"]


def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def compose(*args, **kwargs):
    return run(*COMPOSE, *args, **kwargs)


def revision():
    return subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()


def config(name):
    for line in ENV.read_text(encoding="utf-8-sig").splitlines():
        if line.startswith(name + "="):
            return line.split("=", 1)[1]
    raise SystemExit("Missing setting: " + name)


def initialize(args, key=None):
    if ENV.exists():
        return
    project = "streamkipu-" + secrets.token_hex(6)
    text = (ROOT / ".env.example").read_text(encoding="utf-8")
    values = dict(MYSQL_PASSWORD=secrets.token_hex(32), MYSQL_ROOT_PASSWORD=secrets.token_hex(32),
                  DJANGO_SECRET_KEY=key or secrets.token_hex(32), LOCAL_DEMO="1",
                  FRONTEND_PORT=str(args.front), BACKEND_PORT=str(args.back))
    with ENV.open("x", encoding="utf-8") as out:
        print("COMPOSE_PROJECT_NAME=" + project, file=out)
        for line in text.splitlines():
            field = line.partition("=")[0]
            print(field + "=" + values[field] if field in values else line, file=out)


def create_users():
    with USERS.open("x", encoding="utf-8-sig", newline="") as out:
        writer = csv.writer(out, delimiter=";")
        writer.writerow(["Имя", "Фамилия", "Логин", "Пароль", "Email"])
        for line in (ROOT / "demo/names.txt").read_text(encoding="utf-8").splitlines():
            first, last, name = line.split()
            writer.writerow([first, last, name, "Sk5!" + secrets.token_urlsafe(15), name[5:] + "@example.invalid"])


def start(args, restoring=False):
    first = not ENV.exists()
    initialize(args)
    if config("LOCAL_DEMO") == "1" and not CLIP.exists():
        CLIP.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "demo/streamkipu-demo.mp4", CLIP)
    pending = ROOT / ".demo-pending"
    if first and not restoring:
        pending.touch()
    compose("up", "-d", "--build", "--wait", "frontend")
    if pending.exists() and not restoring:
        if not USERS.exists():
            create_users()
        compose("exec", "-T", "backend", "python", "manage.py", "seed_demo", input=USERS.read_bytes())
        compose("exec", "-T", "backend", "python", "manage.py", "import_catalog", "--apply")
        pending.unlink()
    compose("exec", "-T", "backend", "python", "manage.py", "migrate", "--check")
    model = ROOT / "StreamingCepu/.semantic/e5"
    if all((model / name).is_file() for name in ("model_quantized.onnx", "tokenizer.json")):
        try:
            compose("up", "-d", "--build", "--wait", "rag")
            compose("exec", "-T", "backend", "python", "manage.py", "sync_rag")
        except subprocess.CalledProcessError:
            print("RAG unavailable. Catalog and playback remain available.", file=sys.stderr)
    url = "http://localhost:" + config("FRONTEND_PORT")
    opener = build_opener(ProxyHandler({}))
    for _ in range(90):
        try:
            with opener.open(url + "/static/js/bundle.js", timeout=5) as response:
                if b"<html" not in response.read(128).lower():
                    print("Ready:", url)
                    if USERS.exists():
                        print("Local test accounts:", USERS.name)
                    return
        except OSError:
            pass
        time.sleep(2)
    raise SystemExit("Frontend is not ready. Check docker compose logs frontend")


def db(command, **kwargs):
    return compose("exec", "-T", "db", "sh", "-ec",
                   'export MYSQL_PWD="$MYSQL_PASSWORD"; ' + command, **kwargs)


def backup(path):
    if path.is_relative_to(ROOT):
        raise SystemExit("Choose a private destination outside the repository")
    if config("LOCAL_DEMO") != "1":
        raise SystemExit("Only local demo installations are supported")
    info = {"format": 1, "revision": revision(), "key": config("DJANGO_SECRET_KEY")}
    if path.exists():
        raise SystemExit("Choose a new archive name")
    partial = path.with_name(path.name + ".partial")
    with ZipFile(partial, "x", ZIP_DEFLATED) as z:
        z.writestr("snapshot.json", json.dumps(info))
        dump = db('mysqldump --single-transaction --no-tablespaces --set-gtid-purged=OFF '
                  '--hex-blob --no-create-db -u "$MYSQL_USER" "$MYSQL_DATABASE"', stdout=subprocess.PIPE)
        z.writestr("database.sql", dump.stdout)
        if USERS.exists():
            z.write(USERS, USERS.name)
        for file in MEDIA.rglob("*"):
            if file.is_file() and file.resolve().is_relative_to(MEDIA.resolve()):
                z.write(file, "media/" + file.relative_to(MEDIA).as_posix())
    with ZipFile(partial) as z:
        if z.testzip():
            raise SystemExit("Archive check failed")
    partial.rename(path)
    print("Private unencrypted snapshot:", path.name, info["revision"])


def restore(args, path):
    if ENV.exists() or USERS.exists() or (ROOT / ".demo-pending").exists():
        raise SystemExit("Restore requires a fresh clone. Existing installation preserved.")
    with ZipFile(path) as z:
        info = json.loads(z.read("snapshot.json"))
        if info["format"] != 1 or z.testzip() or not z.getinfo("database.sql").file_size:
            raise SystemExit("Invalid archive")
        if not subprocess.run(["git", "merge-base", "--is-ancestor", info["revision"], "HEAD"]).returncode == 0:
            raise SystemExit("Fetch the source commit before restoring")
        if len(info["key"]) != 64 or not all(c in "0123456789abcdef" for c in info["key"]):
            raise SystemExit("Unexpected Django key format")
        files = []
        for name in z.namelist():
            if name.startswith("media/") and not name.endswith("/"):
                target = (MEDIA / name[6:]).resolve()
                if not target.is_relative_to(MEDIA.resolve()) or ":" in name or "\\" in name:
                    raise SystemExit("Invalid media path")
                if target.exists() and target.read_bytes() != z.read(name):
                    raise SystemExit("Media conflict: " + name)
                files.append((name, target))
        initialize(args, info["key"])
        compose("up", "-d", "--wait", "db")
        mysql = 'mysql -u "$MYSQL_USER" "$MYSQL_DATABASE"'
        if db(mysql + ' -N -e "SHOW TABLES"', stdout=subprocess.PIPE).stdout.strip():
            raise SystemExit("Database not empty")
        db(mysql, input=z.read("database.sql"))
        for name, target in files:
            if not target.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                with z.open(name) as src, target.open("xb") as dst:
                    shutil.copyfileobj(src, dst)
        if USERS.name in z.namelist():
            USERS.write_bytes(z.read(USERS.name))
    start(args, restoring=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["start", "backup", "restore", "stop"])
    parser.add_argument("archive", nargs="?", type=Path)
    parser.add_argument("--front", type=int, default=3000)
    parser.add_argument("--back", type=int, default=8000)
    args = parser.parse_args()
    path = args.archive.resolve() if args.archive else None
    os.chdir(ROOT)
    for var in ("COMPOSE_PROJECT_NAME", "COMPOSE_FILE", "COMPOSE_ENV_FILES", "MYSQL_DATABASE",
                "MYSQL_USER", "MYSQL_PASSWORD", "MYSQL_ROOT_PASSWORD", "DJANGO_SECRET_KEY",
                "FRONTEND_PORT", "BACKEND_PORT", "LOCAL_DEMO"):
        os.environ.pop(var, None)
    if args.action == "start":
        start(args)
    elif args.action == "stop":
        compose("stop")
    elif not path:
        parser.error("Provide the snapshot path")
    elif args.action == "backup":
        backup(path)
    else:
        restore(args, path)
