# QueueSense Technical Architecture

## 1. Design Philosophy

QueueSense splits processing cleanly across two tiers:
1. **Deterministic Edge Node (ESP32):** Must remain accurate, responsive, and readable even if store Wi-Fi or external internet goes down completely. All counting, debouncing, ultrasonic timing, OLED rendering, traffic-light LEDs, and local SoftAP web serving run locally on the ESP32.
2. **Multi-Lane Hub (FastAPI + WebSocket + SQLite):** Aggregates telemetry across $N$ checkout lanes to compute store-wide load-balancing recommendations, SLA compliance, historical peak-hour trends, and business ROI.

---

## 2. Firmware State Machine & Signal Conditioning

### A. Dual IR Gate Anti-Glitch Finite State Machine
- **Active-LOW Optical Detection:** FC-51 modules pull `OUT` LOW when an object breaks the calibrated 15–20 cm IR reflection zone.
- **Edge-Triggered Transition:** Counts occur strictly on `HIGH → LOW` transitions (`entryLow && !prevEntryLow`), preventing a stationary shopper standing inside the gate from incrementing continuously.
- **Per-Gate Cooldown (`1,500 ms`):** Rejects swinging shopping bags, arms, or optical bounce within 1.5 seconds of a valid crossing.
- **Non-Negative Clamping:** Exit triggers never drive `queueCount < 0`, while still incrementing `totalServed` throughput counters.

### B. Ultrasonic Service-Speed Timer (HC-SR04)
- **Polled at 4 Hz (`250 ms`):** Keeps the HTTP server and IR loop responsive using a `25 ms` `pulseIn` timeout.
- **3-Sample Steady Hysteresis (`≤ 80.0 cm`):**
  - Requires **3 consecutive readings** (`750 ms`) within `2–80 cm` to transition `deskBusy = true` and start the billing stopwatch.
  - Requires **3 consecutive readings** outside `80 cm` to transition `deskBusy = false` and commit the completed service interval.
- **Outlier Rejection & EWMA Smoothing:**
  - Intervals `< 5 s` (brief walk-bys) or `> 900 s` (abandoned sensor obstruction) are ignored.
  - Valid durations update the rolling average via Exponentially Weighted Moving Average:

$$\bar{T}_{t} = (1 - \alpha)\,\bar{T}_{t-1} + \alpha\,T_{\text{measured}}, \quad \alpha = 0.30, \quad \bar{T}_t \in [0.3,\, 15.0]\text{ min}$$

### C. Wait-Time & Traffic-Light Classification

$$W_{\text{est}} = N_{\text{queue}} \times \bar{T}_{t}$$

| Estimated Wait $W_{\text{est}}$ | Status Band | LED Output |
|---|---|---|
| `0.0 – 5.0 mins` | `FAST` | Yellow OFF, Red OFF |
| `5.1 – 10.0 mins` | `MODERATE` | **Yellow ON** (`GPIO 26`) |
| `> 10.0 mins` | `BUSY` | **Red ON** (`GPIO 25`) |

---

## 3. Zero-Dependency SSD1306 I2C Driver

To eliminate brittle library version mismatches in Arduino IDE / PlatformIO, `firmware/QueueSense/QueueSense.ino` embeds a compact `1,024-byte` (`128 × 64 / 8`) monochrome framebuffer and `5×7` PROGMEM ASCII font driving the SSD1306 controller directly over hardware `Wire` (`SDA=21`, `SCL=22`, `400 kHz`, address `0x3C`).

---

## 4. Multi-Lane Hub & Load Balancer (`backend/queuesense_hub/`)

- **Fastest-Lane Recommender (`recommend_fastest_lane`):** Minimizes tuple `(estimated_wait_min, avg_billing_min, desk_busy, lane_id)` so shoppers are directed to the genuinely quickest counter—not just the shortest visual line.
- **Imbalance & SLA Alerting (`generate_operational_alerts`):** Emits `high` alerts when any lane exceeds `10.0 mins` and `medium` alerts when inter-lane wait spread reaches `≥ 6.0 mins`.
- **1 Hz WebSocket Streaming (`/ws/live`):** Broadcasts serialized `StoreSnapshot` state to connected Manager Command Centers and `/kiosk` digital signage displays.
- **SQLite Telemetry Persistence (`storage.py`):** Logs periodic multi-lane snapshots for throughput auditing and trend inspection.
