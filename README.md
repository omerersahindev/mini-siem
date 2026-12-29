# Mini-SIEM

Yerel çalışan, kural tabanlı log toplama ve alarm sistemi. / A local, rule-based log collection and alerting system.

## Kurulum / Setup (Python 3.11+)
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
python scripts/simulator.py    # ikinci terminal / second terminal
pytest -q
```
Docker: `docker compose up --build`

Panel/Dashboard: http://127.0.0.1:8000 — API docs: `/docs`

## API
| Uç / Endpoint | Açıklama / Description |
|---|---|
| `GET /health` | Sağlık / Health |
| `POST /api/v1/logs` | JSON, `{"raw_message": ...}` veya/or `{"logs": [...]}` |
| `GET /api/v1/logs` | `source_ip, event_type, status, limit, offset` |
| `GET /api/v1/alerts` | `severity, status, limit, offset` |
| `PATCH /api/v1/alerts/{id}/status` | `open → acknowledged → resolved` |

```bash
curl -X POST http://127.0.0.1:8000/api/v1/logs -H "Content-Type: application/json" -H "X-API-Key: $API_KEY" \
  -d '{"source_ip":"10.0.0.5","service":"nginx","event_type":"http_request","status":"404"}'
```

## Kurallar / Rules
`rules/*.yaml` dosyası ekleyip uygulamayı yeniden başlatın. / Add a YAML file and restart.
Alanlar / Fields: `id, name, description, severity, match{event_type,status}, threshold{count,window_seconds}, group_by: source_ip`.

Aynı kural ve IP için açık, güncel alarm varsa sayacı artar; onaylanmış (acknowledged) alarmdan sonra yeni olaylar yeni alarm açabilir. / Open alerts are deduplicated; after acknowledgement, new events may open a new alert.

## Sınırlar / Limitations
- `/api/v1/*` için `.env` içindeki `API_KEY` ve `X-API-Key` başlığı gerekir. HTTPS yoktur; localhost'ta tutun. / API key required; no HTTPS, keep it on localhost.
- Yılsız syslog saatleri UTC kabul edilir. / Year-less syslog times are assumed to be UTC.
- Tek Uvicorn worker için tasarlanmıştır. / Designed for a single worker.
