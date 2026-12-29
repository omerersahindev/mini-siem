"""Demo trafiği üretir: normal istekler, SSH brute force ve 404 taraması."""
import argparse
from datetime import datetime, timezone
import os
from pathlib import Path

import httpx
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
HEADERS = {"X-API-Key": os.getenv("API_KEY", "")}


def http_log(ip: str, path: str, status: int) -> dict[str, str]:
    """Yapılandırılmış HTTP logu üretir."""
    return {"source_ip": ip, "service": "nginx", "event_type": "http_request",
            "status": str(status), "raw_message": f"GET {path} {status}"}


def ssh_line(ip: str, result: str, user: str) -> dict[str, str]:
    """auth.log biçiminde satır üretir."""
    stamp = datetime.now(timezone.utc).strftime("%b %d %H:%M:%S")
    return {"raw_message": f"{stamp} web01 sshd[1234]: {result} password for {user} from {ip} port 50222 ssh2"}


def main() -> None:
    """Senaryoları API'ye gönderir."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    url = parser.parse_args().url
    events = [http_log("192.168.1.10", p, 200) for p in ("/", "/products", "/about")]
    events.append(ssh_line("192.168.1.11", "Accepted", "deploy"))
    events += [ssh_line("203.0.113.50", "Failed", "root") for _ in range(6)]
    events.append(ssh_line("203.0.113.50", "Accepted", "root"))
    events += [http_log("198.51.100.23", f"/admin{i}", 404) for i in range(12)]
    try:
        with httpx.Client(base_url=url, timeout=10, headers=HEADERS) as client:
            for event in events:
                client.post("/api/v1/logs", json=event).raise_for_status()
            for a in client.get("/api/v1/alerts").raise_for_status().json():
                print(f"[{a['severity']}] {a['rule_name']} {a['source_ip']} x{a['event_count']}")
    except httpx.HTTPError as exc:
        raise SystemExit(f"API hatası: {exc}") from exc


if __name__ == "__main__":
    main()
