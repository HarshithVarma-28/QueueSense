# REST & WebSocket API Specification

QueueSense exposes two compatible HTTP interfaces:
1. **On-Device ESP32 SoftAP API** (`http://192.168.4.1`)
2. **Multi-Lane Store Hub API** (`http://localhost:8000`)

---

## 1. On-Device ESP32 Endpoints (`192.168.4.1`)

| Method | Path | Description |
|---|---|---|
| `GET` | `/` | Serves the live QueueSense counter dashboard HTML |
| `GET` | `/api/status` | Returns JSON counter state (`queue_count`, `avg_billing_min`, `estimated_wait_min`, `status_band`, `desk_busy`, `total_served`) |
| `POST` | `/api/entry` | Increments queue count (`+1`) for calibration/demo |
| `POST` | `/api/exit` | Decrements queue count (`-1`, clamped at 0) and increments `total_served` |
| `POST` | `/api/reset` | Resets queue count, total served, and restores `2.0 min` default average |

---

## 2. Multi-Lane Store Hub Endpoints (`:8000`)

### Health & Dashboards
- `GET /health` — Service status, active lane count, simulator flag.
- `GET /` — Multi-Lane Command Center & Business ROI UI.
- `GET /kiosk` — Customer-facing entrance digital signage board.
- `GET /docs` — Interactive OpenAPI / Swagger UI.

### Live Lane State & Hardware Ingestion
- `GET /api/v1/lanes` — Full `StoreSnapshot` with all lanes, `fastest_lane_id`, SLA compliance, and load-balancing alerts.
- `POST /api/v1/telemetry` — Accepts JSON telemetry from ESP32 nodes:
  ```bash
  curl -X POST http://127.0.0.1:8000/api/v1/telemetry \
    -H "Content-Type: application/json" \
    -d '{
      "lane_id": "LANE-01",
      "lane_label": "KLH Canteen Counter",
      "queue_count": 4,
      "avg_billing_min": 2.0,
      "desk_busy": false,
      "desk_distance_cm": 165.0,
      "total_served": 13,
      "uptime_sec": 300,
      "last_event": "+1 Entry (IR Gate)"
    }'
  ```
- `POST /api/v1/lanes/{lane_id}/entry` — Trigger `+1` shopper entry.
- `POST /api/v1/lanes/{lane_id}/exit` — Trigger `-1` shopper exit.
- `POST /api/v1/lanes/{lane_id}/desk` — Simulate ultrasonic desk presence & service completion (`{"busy": false, "distance_cm": 160, "service_seconds": 75}`).
- `POST /api/v1/lanes/{lane_id}/reset` — Reset a specific lane.
- `POST /api/v1/simulator/toggle` — Pause or resume the multi-lane Poisson traffic simulator.

### Analytics & Business ROI
- `POST /api/v1/analytics/roi` — Compute CapEx, monthly recovered revenue, payback days, and 1-year ROI %:
  ```bash
  curl -X POST http://127.0.0.1:8000/api/v1/analytics/roi \
    -H "Content-Type: application/json" \
    -d '{"num_lanes": 4, "daily_customers": 600, "avg_basket_value_inr": 450, "peak_walkout_rate_pct": 8}'
  ```
- `GET /api/v1/analytics/history?limit=80` — Fetch persisted SQLite historical telemetry records.

### Real-Time WebSocket Stream
- `WS /ws/live` — Pushes JSON `StoreSnapshot` updates every `1.0 s` and immediately upon any hardware telemetry packet or manual action.
