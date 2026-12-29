"""JSON ve SSH auth.log ayrıştırıcıları."""
import ipaddress
import json
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from pydantic import ValidationError

from app.models import LogEvent, utcnow
from app.schemas import LogIn, RawLogIn

# Satır başından bağlanır ve IP satır sonundan alınır: kullanıcı adıyla sahte IP enjekte edilemez.
SSH_RE = re.compile(
    r"^(?P<ts>[A-Z][a-z]{2}\s+\d{1,2} \d\d:\d\d:\d\d|\d{4}-\d\d-\d\dT\S+)\s+\S+\s+"
    r"sshd(?:-session)?(?:\[\d+\])?:\s+(?P<result>Failed|Accepted) password for "
    r"(?:invalid user )?(?P<user>.*) from (?P<ip>\S+) port \d+(?: ssh\d)?$"
)


class ParseError(ValueError):
    """Log ayrıştırılamadı."""


@dataclass
class SSHRecord:
    """SSH satırından çıkarılan alanlar."""

    timestamp: datetime
    username: str
    source_ip: str
    status: str


def _parse_time(value: str, now: datetime) -> datetime:
    """Syslog (yılsız, UTC varsayılır) veya ISO 8601 zamanını çözer."""
    if value[0].isdigit():
        parsed = datetime.fromisoformat(value)
        return parsed.astimezone(timezone.utc) if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    text = " ".join(value.split())
    parsed = datetime.strptime(f"{now.year} {text}", "%Y %b %d %H:%M:%S").replace(tzinfo=timezone.utc)
    if parsed > now + timedelta(days=1):  # yıl dönümü: Aralık logu Ocak'ta geldi
        parsed = parsed.replace(year=now.year - 1)
    return parsed


def parse_ssh(line: str, now: datetime | None = None) -> SSHRecord:
    """Bir auth.log satırını ayrıştırır."""
    match = SSH_RE.match(line.strip())
    if not match:
        raise ParseError("Desteklenmeyen log satırı")
    try:
        ip = str(ipaddress.ip_address(match["ip"]))
        timestamp = _parse_time(match["ts"], now or utcnow())
    except ValueError as exc:
        raise ParseError(f"Geçersiz IP veya tarih: {exc}") from exc
    status = "failed" if match["result"] == "Failed" else "success"
    return SSHRecord(timestamp, match["user"], ip, status)


def normalize(item: LogIn | RawLogIn) -> LogEvent:
    """Girdiyi LogEvent'e dönüştürür; ham satır JSON veya SSH olabilir."""
    if isinstance(item, RawLogIn):
        line = item.raw_message.strip()
        if line.startswith("{"):
            try:
                item = LogIn.model_validate_json(line)
            except ValidationError as exc:
                raise ParseError(f"Geçersiz JSON log: {exc.errors()[0]['msg']}") from exc
        else:
            record = parse_ssh(line)
            return LogEvent(
                timestamp=record.timestamp, source_ip=record.source_ip, service="ssh",
                event_type="ssh_login", status=record.status, raw_message=line,
            )
    return LogEvent(
        timestamp=item.timestamp or utcnow(),
        source_ip=str(item.source_ip),
        service=item.service.strip().lower(),
        event_type=item.event_type.strip().lower(),
        status=item.status.strip().lower(),
        raw_message=item.raw_message or json.dumps(item.model_dump(mode="json")),
    )
