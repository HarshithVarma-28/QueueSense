# Changelog

All notable changes to **QueueSense** are documented in this file.

## [1.0.0] - 2027-01-01
### Added
- **ESP32 Edge Firmware (`firmware/QueueSense/QueueSense.ino`):** Zero-dependency SSD1306 I2C OLED driver, dual FC-51 IR gates (`D13`/`D12`) with `1.5s` anti-glitch cooldown, HC-SR04 ultrasonic desk timer (`D5`/`D18`) with 3-sample hysteresis and EWMA billing-speed adaptation, traffic-light LEDs (`D26`/`D25`), SoftAP Web UI (`192.168.4.1`), and optional Hub telemetry push.
- **PlatformIO & Wokwi Simulation:** Added `firmware/platformio.ini`, `simulation/diagram.json`, and `simulation/wokwi.toml`.
- **Multi-Lane Store Hub (`backend/queuesense_hub/`):** FastAPI REST + `1 Hz` WebSocket server, SQLite telemetry storage, Poisson store-traffic simulator, fastest-lane recommender, operational alerts, and Business ROI calculator.
- **Commercial Web Dashboards (`dashboard/`):** Store Manager Command Center (`index.html`) with live trend chart & interactive ROI calculator, plus Customer Entrance Signage Kiosk (`kiosk.html`).
- **Verification & DevOps:** `unittest`/`pytest` unit and API integration tests, Dockerfile, Docker Compose, GitHub Actions CI, hardware schematic SVG, and complete product/business/engineering documentation.
