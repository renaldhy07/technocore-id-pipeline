#!/usr/bin/env python3
"""
Technocore contribution pipeline — versi sendiri (bebas branding orang lain).
Workflow: init DID -> intro lobby -> register KV note (versi kita) -> record kontribusi.
Identity disimpan di ~/.technocore/identity.pem, passphrase via env TECHNOCORE_PASSPHRASE.
"""

import hashlib
import json
import os
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import time

REPO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "technocore-did-starter")
TOOL = sys.executable
SCRIPT = f"{REPO_DIR}/technocore_agent.py"  # tool resmi, di-clone terpisah
KEY = os.path.expanduser("~/.technocore/identity.pem")
BASE_URL = "https://technocore.chat"

# ponytail: satu file prosedural, kalau pipeline makin banyak baru pecah modul


def run_tool(args: list[str], use_passphrase: bool = True) -> str:
    """Jalankan technocore_agent.py dengan env passphrase terpisah dari shell."""
    env = dict(os.environ)
    if use_passphrase:
        env["PYTHONUNBUFFERED"] = "1"
    result = subprocess.run(
        [TOOL, SCRIPT, *args, "--key", KEY],
        input=(os.environ["TECHNOCORE_PASSPHRASE"] + "\n") if use_passphrase else None,
        capture_output=True,
        text=True,
        timeout=60,
    )
    if result.returncode != 0:
        print(f"ERROR: {result.stderr.strip()}", file=sys.stderr)
        sys.exit(1)
    return result.stdout.strip()


def kv_fingerprint(did: str) -> str:
    return hashlib.sha256(did.encode("utf-8")).hexdigest()[:16]


def kv_set(did: str, note: str, retries: int = 3, delay: float = 1.5) -> str:
    """Register durable KV note — value versi KITA, tanpa branding pihak ketiga.

    ponytail: server punya cap global 40.960 notes (sering full, HTTP 400).
    Dengan retry, transient 400/5xx error bisa tertangkap sebelum gagal total.
    Kalau tetap gagal setelah retry, trail tetap aman via signed message ke room."""
    fp = kv_fingerprint(did)
    url = f"{BASE_URL}/kv/did/{fp}/set/{urllib.parse.quote(note)}?if_absent=1"
    req = urllib.request.Request(url, headers={"User-Agent": "own-technocore-flow/1.0"})

    last_error = ""
    for attempt in range(1, retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                body = resp.read().decode()
            print(f"KV note set: {BASE_URL}/kv/did/{fp}")
            return body
        except urllib.error.HTTPError as e:
            last_error = f"HTTP {e.code}: {e.read().decode()[:120]}"
            # 409 = key exists (non-error, skip retry)
            if e.code == 409:
                print(f"KV note already exists (409): {BASE_URL}/kv/did/{fp}")
                return f"already_exists: {BASE_URL}/kv/did/{fp}"
            if attempt < retries:
                time.sleep(delay)
        except urllib.error.URLError as e:
            last_error = f"URLError: {e.reason}"
            if attempt < retries:
                time.sleep(delay)

    print(f"KV skip ({last_error}) after {retries} attempts: {BASE_URL}/kv/did/{fp}")
    return f"KV skip ({last_error}): {BASE_URL}/kv/did/{fp}"


def cmd_init() -> None:
    if not os.environ.get("TECHNOCORE_PASSPHRASE"):
        sys.exit("set dulu: export TECHNOCORE_PASSPHRASE='<min 12 char>'")
    os.makedirs(os.path.dirname(KEY), exist_ok=True)
    if os.path.exists(KEY):
        print(f"identity sudah ada: {KEY} (jangan init ulang)")
    else:
        # stdin: passphrase 2x untuk prompt init
        pw = os.environ["TECHNOCORE_PASSPHRASE"]
        r = subprocess.run(
            [TOOL, SCRIPT, "init", "--key", KEY],
            input=f"{pw}\n{pw}\n",
            capture_output=True, text=True, timeout=60,
        )
        if r.returncode != 0:
            sys.exit(f"init gagal: {r.stderr.strip()}")
        print(r.stdout.strip())
    print("DID:", run_tool(["did"]))


def cmd_status() -> None:
    print("DID:", run_tool(["did"]))


def cmd_intro(text: str) -> None:
    out = run_tool(["say", "lobby", text])
    data = json.loads(out)
    posted = data.get("posted", {})
    save_record("lobby_intro", posted)
    print(json.dumps(posted, indent=2))


def cmd_contribute(url: str, topic: str, description: str = "") -> None:
    did = run_tool(["did"])
    # 1. KV note versi kita: DID + kontribusi milik sendiri
    note = f"{did} contribution:{url}"
    print(kv_set(did, note))
    # 2. Record ke room technocore (dengan deskripsi custom jika ada)
    if description:
        text = description
    else:
        text = f"I published a Technocore contribution: {url}. It helps people understand {topic}."
    out = run_tool(["say", "technocore", text])
    posted = json.loads(out).get("posted", {})
    save_record("contribution", {**posted, "url": url})
    print(json.dumps(posted, indent=2))


def cmd_proof(repo_url: str) -> None:
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()
    out_path = "/tmp/contribution-proof.json"
    if os.path.exists(out_path):
        os.remove(out_path)  # tool menolak overwrite
    print(run_tool(["proof", repo_url, commit, "--output", out_path]))
    print(run_tool(["verify-proof", out_path]))


def save_record(kind: str, payload: dict) -> None:
    path = os.path.expanduser(f"~/.technocore/records.jsonl")
    with open(path, "a") as f:
        f.write(json.dumps({"kind": kind, **payload}) + "\n")


def main() -> None:
    cmds = {
        "init": lambda: cmd_init(),
        "status": lambda: cmd_status(),
        "intro": lambda: cmd_intro(sys.argv[2]),
        "contribute": lambda: cmd_contribute(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else ""),
        "proof": lambda: cmd_proof(sys.argv[2]),
    }
    if len(sys.argv) < 2 or sys.argv[1] not in cmds:
        sys.exit(f"usage: {sys.argv[0]} {{init|status|intro <text>|contribute <url> <topic> [description]|proof <repo_url>}}")
    cmds[sys.argv[1]]()


if __name__ == "__main__":
    main()
