"""Ayrıştırıcı testleri."""
from datetime import datetime, timezone

import pytest

from app.schemas import LogIn, RawLogIn
from app.services.parser import ParseError, normalize, parse_ssh

NOW = datetime(2027, 1, 1, 0, 5, tzinfo=timezone.utc)
LINE = "Dec 31 23:59:00 host sshd[1]: Failed password for invalid user admin from 10.0.0.1 port 22 ssh2"


def test_failed_ssh_and_year_rollover() -> None:
    """Alanlar ve yıl dönümü doğru çözülür."""
    record = parse_ssh(LINE, NOW)
    assert (record.username, record.source_ip, record.status) == ("admin", "10.0.0.1", "failed")
    assert record.timestamp.year == 2026


def test_username_cannot_spoof_ip() -> None:
    """Kullanıcı adına gömülü IP dikkate alınmaz."""
    line = LINE.replace("admin", "x from 8.8.8.8 port 1 ssh2")
    assert parse_ssh(line, NOW).source_ip == "10.0.0.1"


def test_accepted_and_invalid() -> None:
    """Başarılı giriş çözülür, bozuk satır reddedilir."""
    assert parse_ssh(LINE.replace("Failed", "Accepted"), NOW).status == "success"
    with pytest.raises(ParseError):
        parse_ssh("merhaba", NOW)


def test_json_normalization() -> None:
    """Takma adlar ve JSON satırı normalize edilir."""
    data = {"ip": "10.0.0.2", "service": "Nginx", "event_type": "HTTP_REQUEST", "status": 404}
    assert normalize(LogIn.model_validate(data)).status == "404"
    raw = '{"ip":"10.0.0.2","service":"a","event_type":"b","status":"c"}'
    assert normalize(RawLogIn(raw_message=raw)).source_ip == "10.0.0.2"
