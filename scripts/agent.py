"""Bir auth.log dosyasını izler ve yeni SSH satırlarını API'ye gönderir."""
import argparse
import time
import os
from pathlib import Path

import httpx
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
HEADERS = {"X-API-Key": os.getenv("API_KEY", "")}


def send(client: httpx.Client, line: str) -> None:
    """Satırı gönderir; API'ye ulaşılamazsa tekrar dener."""
    while True:
        try:
            response = client.post("/api/v1/logs", json={"raw_message": line[:8192]})
            if response.status_code == 401:
                raise SystemExit("API anahtarı reddedildi: .env dosyasını kontrol edin")
            if response.status_code != 422:
                response.raise_for_status()
                print("Gönderildi:", line)
            else:
                print("Atlandı (desteklenmiyor):", line)
            return
        except httpx.HTTPError as exc:
            print("API hatası, 3 sn sonra tekrar:", exc)
            time.sleep(3)


def follow(path: Path, client: httpx.Client, from_start: bool) -> None:
    """Dosyaya eklenen tam satırları işler; dosya sıfırlanırsa baştan okur."""
    offset = 0 if from_start else path.stat().st_size
    while True:
        try:
            if path.stat().st_size < offset:
                offset = 0
            with path.open("rb") as handle:
                handle.seek(offset)
                for raw in handle:
                    if not raw.endswith(b"\n"):
                        break
                    offset += len(raw)
                    line = raw.decode("utf-8", errors="replace").strip()
                    if "sshd" in line and "password for" in line:
                        send(client, line)
        except FileNotFoundError:
            offset = 0
        time.sleep(1)


def main() -> None:
    """Argümanları okuyup izlemeyi başlatır."""
    parser = argparse.ArgumentParser()
    parser.add_argument("file", type=Path)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--from-start", action="store_true")
    args = parser.parse_args()
    if not args.file.is_file():
        raise SystemExit(f"Dosya bulunamadı: {args.file}")
    with httpx.Client(base_url=args.url, timeout=10, headers=HEADERS) as client:
        print("İzleniyor:", args.file, "(çıkış: Ctrl+C)")
        try:
            follow(args.file, client, args.from_start)
        except KeyboardInterrupt:
            print("Durduruldu")


if __name__ == "__main__":
    main()
