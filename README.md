<div align="center">

# QueueSense

### *"Know Your Wait Before You Stand!"*

**Real-Time IoT Queue Telemetry, Dynamic Wait-Time Estimation & Multi-Lane Store Command Center**

[![CI](https://img.shields.io/badge/CI-GitHub%20Actions-2088FF?logo=github-actions&logoColor=white)](.github/workflows/ci.yml)
[![Firmware](https://img.shields.io/badge/MCU-ESP32%20DevKit%20V1-E7352C?logo=espressif&logoColor=white)](firmware/QueueSense/QueueSense.ino)
[![Backend](https://img.shields.io/badge/Backend-FastAPI%20%2B%20WebSockets-009688?logo=fastapi&logoColor=white)](backend/queuesense_hub/app.py)
[![Simulation](https://img.shields.io/badge/Sim-Wokwi%20Ready-4B32C3)](simulation/diagram.json)
[![BOM Cost](https://img.shields.io/badge/Per--Lane%20BOM-%3C%20%E2%82%B91%2C500%20(~%2418)-22C55E)](hardware/WIRING_AND_BOM.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

</div>

---

## Why QueueSense Exists

Shoppers never abandon a checkout line because they hate paying—they abandon it because **waiting time is invisible**. A line with two overflowing monthly grocery carts looks shorter than a line with five people buying one coffee, yet takes three times longer. That blind guesswork creates:

- **Walk-Out Revenue Loss:** Impatient customers drop baskets during lunch rushes and weekend peaks.
- **Severe Lane Imbalance:** One counter jams at 14+ minutes while the counter beside it sits nearly empty.
- **Blind Staffing:** Store managers spot bottlenecks *after* complaints happen, not before.

**QueueSense** turns every checkout counter into a **live traffic-light scoreboard**—combining low-cost **ESP32 edge sensor nodes** (`< ₹1,500 / ~$18` per lane) with a real-time **OLED counter display**, an onboard **Wi-Fi SoftAP web monitor**, and an optional **Multi-Lane Command Center & Customer Entrance Signage Hub**.

---

## Hardware Execution & Live Demo Showcase

| 1. Breadboard Hardware Assembly | 2. Enclosed Counter Unit (Live OLED) | 3. Live ESP32 Web Dashboard (`192.168.4.1`) |
| :---: | :---: | :---: |
| ![Breadboard Assembly](media/photos/breadboard_assembly.jpg) | ![Enclosed Prototype OLED](media/photos/enclosed_prototype_oled.jpg) | ![Live Web Dashboard](media/photos/live_web_dashboard.jpg) |
| ESP32 DevKit V1 + Dual FC-51 IR Gates + HC-SR04 + 0.96" SSD1306 OLED + Status LEDs | Live OLED readout (`WAIT: 0M`, `IN LINE: 0 [FAST]`, `AVG: 2.0M DESK: FREE`) + Traffic LEDs | Zero-internet SoftAP (`QueueSense-KLH-B08`) updating every 1 second with calibration controls |

### Execution & Assembly Videos

| Video | Focus | Location |
|---|---|---|
| **Real-Kit Hardware Assembly & Execution Guide** | Pin-by-pin ESP32 wiring, OLED header soldering, 1kΩ/2kΩ divider, firmware flash, cardboard checkout rig | [QueueSense_Real_Kit_Assembly_Guide.mp4](media/videos/QueueSense_Real_Kit_Assembly_Guide.mp4) |
| **System Walkthrough & Live Demo Guide** | End-to-end architecture, IR anti-glitch demo, ultrasonic billing timer & presentation walkthrough | [QueueSense_Assembly_and_Presentation_Guide.mp4](media/videos/QueueSense_Assembly_and_Presentation_Guide.mp4) |

> See [Demo, Videos & Presentation Assets](docs/DEMO_AND_MEDIA.md) for slide decks (`B08.pptx`, `QueueSense_B08_Presentation.pptx`) and full media index.

---

## Built for Business Owners: High-Impact Use Cases & ROI

QueueSense delivers the visibility of ₹50,000+ overhead AI camera systems at **1/30th the cost**, with **zero privacy concerns** (no cameras, no PII, pure IR + ultrasonic presence sensing).

| Industry | Pain Point Solved | Business Outcome |
|---|---|---|
| **Supermarkets & Hypermarkets** | Shoppers picking short-looking trolley lanes that stall for 15+ minutes | Self-balancing lanes, fewer abandoned baskets, instant entrance signage |
| **Campus Canteens & QSRs** | 12:30 PM lunch-rush bottlenecks & students walking out before ordering | Faster table/counter turnover & live wait checks from students' phones |
| **Clinics, Pharmacies & Labs** | Anxious patients crowding reception desks asking *"How much longer?"* | Calm waiting areas, real-time billing/token pace tracking |
| **Banks & Retail Service Desks** | Uneven counter utilization between express queries and complex requests | Dynamic SLA alerts (`>10 mins`) tell supervisors when to open an express desk |

### Unit Economics & Payback Snapshot

For a **4-counter store** serving **600 daily customers** (`₹450` avg basket, `8%` peak walkout rate, `35%` walkout recovery):
- **Total Hardware Investment (4 Lanes):** **₹5,780 (~$69 USD)** at ₹1,445/lane prototype cost (drops to **~₹965/lane** in bulk).
- **Recovered Revenue:** **~₹7,560/day** (`~₹2,26,800/month`).
- **Payback Period:** **< 1 day** of live peak-hour operation.

Run custom store numbers live inside the **Business ROI Calculator** on the [Store Command Center](dashboard/index.html), or read the full [Commercial Business Case & ROI Playbook](docs/BUSINESS_CASE_AND_ROI.md).

---

## System Architecture: *Eyes → Brain → Voice → Store Hub*

```mermaid
flowchart LR
    subgraph EYES["1. THE EYES (Edge Sensors)"]
        IR1["Entry IR Gate (GPIO 13)<br/>+1 Shopper • 1.5s Debounce"]
        IR2["Exit IR Gate (GPIO 12)<br/>-1 Shopper • 1.5s Debounce"]
        US["HC-SR04 Ultrasonic (GPIO 5 / 18)<br/>5V→3.3V 1kΩ/2kΩ Divider<br/>3-Sample Hysteresis ≤80cm"]
    end

    subgraph BRAIN["2. THE BRAIN (ESP32 Firmware)"]
        FSM["Anti-Glitch Counting FSM<br/>+ EWMA Service Timer (α=0.30)"]
        MATH["Wait = Queue Count × Avg Billing Time<br/>FAST ≤5m | MODERATE 6-10m | BUSY >10m"]
        FSM --> MATH
    end

    subgraph VOICE["3. LOCAL LANE OUTPUT"]
        OLED["0.96&quot; SSD1306 I2C OLED (0x3C)<br/>Zero-Library Built-in Driver"]
        LED["Traffic-Light LEDs<br/>Yellow (D26) • Red (D25)"]
        AP["SoftAP Web UI (192.168.4.1)<br/>QueueSense-KLH-B08"]
    end

    subgraph HUB["4. MULTI-LANE STORE HUB (Optional)"]
        API["FastAPI + WebSocket Server<br/>SQLite Telemetry • Load Balancer"]
        CMD["Manager Command Center<br/>Alerts • Charts • ROI Engine"]
        KIOSK["Entrance Signage Kiosk (/kiosk)<br/>Fastest Lane Routing"]
        API --> CMD
        API --> KIOSK
    end

    IR1 --> FSM
    IR2 --> FSM
    US --> FSM
    MATH --> OLED
    MATH --> LED
    MATH --> AP
    MATH -. "POST /api/v1/telemetry" .-> API
```

---

## Engineering Highlights

1. **Zero-Dependency Embedded Firmware ([`QueueSense.ino`](firmware/QueueSense/QueueSense.ino)):** Compiles cleanly on ESP32 Arduino Core / PlatformIO without third-party OLED or sensor libraries—includes a custom 1 KB SSD1306 framebuffer + 5×7 PROGMEM ASCII bitmap renderer.
2. **Hardware Protection & Signal Integrity ([`WIRING_AND_BOM.md`](hardware/WIRING_AND_BOM.md)):** Protects the 3.3V ESP32 GPIO 18 input from the HC-SR04's 5V `ECHO` line via a `1 kΩ / 2 kΩ` resistive divider (`3.33V` safe level).
3. **Anti-Glitch Finite State Machine:** Combines edge-triggered IR sensing with a `1,500 ms` per-gate cooldown (eliminating swinging-bag double counts) and a 3-sample ultrasonic hysteresis filter (`≤ 80 cm`) before starting/stopping the service timer.
4. **Adaptive EWMA Billing-Speed Estimation:** Dynamically adapts to basket size (coffee vs. full trolley) using Exponentially Weighted Moving Average (`α = 0.30`), rejecting `< 5s` hand-wave glitches and `> 15 min` outliers.
5. **Multi-Lane Edge-to-Cloud Hub ([`backend/queuesense_hub`](backend/queuesense_hub/)):** FastAPI + `1 Hz` WebSocket broadcast engine + SQLite telemetry persistence + Poisson store-traffic simulator + automated load-balancing alerts and fastest-lane routing.
6. **Verified & CI-Backed:** Full `unittest`/`pytest` suite covering firmware FSM invariants, EWMA math, REST/WebSocket integration, SQLite persistence, and ROI calculations, plus GitHub Actions CI for backend tests, Ruff linting, Wokwi JSON validation, and PlatformIO firmware compilation.

---

## Quick Start

### Option A — Complete Desktop App (`QueueSense-Setup-x64.exe` / `QueueSense.exe` / macOS)

1. Download **`QueueSense-Setup-x64.exe`** (Windows Installer with Start Menu & Desktop shortcut), **`QueueSense.exe`** (portable Windows app with built-in *"Install to PC"* button), or **`QueueSense-macOS.zip`** from **[GitHub Releases](https://github.com/HarshithVarma-28/QueueSense/releases)**.
2. Plug your QueueSense ESP32 into any USB port and open **QueueSense Studio**.
3. **Zero External Tools Needed:** Auto-connects over USB (`115200` baud), displays the live OLED Digital Twin + HC-SR04 Ultrasonic Radar, and embeds the Multi-Lane Store Hub, Entrance Kiosk, ROI Studio, Hardware Pinout Schematic, Both Execution Videos, Built-In Guides, and 1-Click `QueueSense.ino` Firmware Download.

### Option B — Install Python Package (`pip`) or Docker Container (GitHub Packages)

```bash
# Install directly from GitHub as a Python package + CLI tools
pip install "git+https://github.com/HarshithVarma-28/QueueSense.git"
queuesense-hub       # Starts Multi-Lane Hub on :8000
queuesense-desktop   # Launches Desktop Studio window

# Or pull the multi-arch container from GitHub Packages (amd64 / arm64 / Raspberry Pi)
docker pull ghcr.io/harshithvarma-28/queuesense-hub:latest
docker run -p 8000:8000 ghcr.io/harshithvarma-28/queuesense-hub:latest
```

### Option C — Run From Source or Docker Compose

```bash
# 1. Install dev dependencies & run tests
pip install -r requirements-dev.txt
python -m unittest discover -s tests -v

# 2. Start the live Command Center, Simulator & WebSocket Hub
python run_hub.py
# Or: docker compose up --build
```

### Option C — Flash Real ESP32 Hardware

1. Wire the kit using [`hardware/pinout.svg`](hardware/pinout.svg) and [`docs/ASSEMBLY_GUIDE.md`](docs/ASSEMBLY_GUIDE.md).
2. Flash [`firmware/QueueSense/QueueSense.ino`](firmware/QueueSense/QueueSense.ino) via **Arduino IDE** (`ESP32 Dev Module`, `115200` baud) or **PlatformIO**:
   ```bash
   pio run -d firmware -t upload
   ```
   *(Tip: If upload hangs while GPIO 12 is wired to the Exit IR module, temporarily unplug the D12 jumper during flashing.)*
3. Connect any smartphone or laptop to Wi-Fi **`QueueSense-KLH-B08`** (password: `queuesense`) and open **`http://192.168.4.1`**.

### Option D — Simulate Hardware in Wokwi

Open [`simulation/diagram.json`](simulation/diagram.json) and [`simulation/wokwi.toml`](simulation/wokwi.toml) in the VS Code Wokwi extension to test the ESP32 + OLED + HC-SR04 + IR gate pushbuttons + Traffic-Light LEDs without physical hardware.

---

## Repository Structure

```text
queuesense/
├── firmware/
│   ├── QueueSense/QueueSense.ino     # Zero-dependency ESP32 firmware (OLED + IR + HC-SR04 + SoftAP)
│   └── platformio.ini                # PlatformIO build configuration
├── backend/queuesense_hub/
│   ├── app.py                        # FastAPI REST + 1 Hz WebSocket Hub
│   ├── engine.py                     # Anti-glitch FSM, EWMA estimator, Load Balancer & ROI engine
│   ├── models.py                     # Pydantic v2 telemetry & analytics schemas
│   ├── simulator.py                  # Multi-lane Poisson store-traffic simulator
│   └── storage.py                    # SQLite telemetry persistence
├── dashboard/
│   ├── index.html                    # Store Manager Command Center + Live Chart + ROI Calculator
│   └── kiosk.html                    # Customer-Facing Entrance Digital Signage Board
├── hardware/
│   ├── pinout.svg                    # Visual schematic & voltage-divider safety diagram
│   └── WIRING_AND_BOM.md             # Pin table, 5V->3.3V divider math & unit economics BOM
├── simulation/
│   ├── diagram.json                  # Wokwi ESP32 hardware simulation circuit
│   └── wokwi.toml                    # Wokwi port forwarding & firmware path
├── tests/
│   ├── test_engine.py                # Unit tests for FSM, EWMA, load balancer & ROI
│   └── test_api.py                   # FastAPI REST, SQLite & WebSocket integration tests
├── docs/
│   ├── ARCHITECTURE.md               # Deep system design & math specification
│   ├── ASSEMBLY_GUIDE.md             # Step-by-step physical build & calibration playbook
│   ├── API_SPEC.md                   # Firmware & Hub REST/WebSocket endpoint reference
│   ├── BUSINESS_CASE_AND_ROI.md      # Commercial deployment guide & ROI analysis
│   ├── DEMO_AND_MEDIA.md             # Videos, hardware photos & presentation deck index
│   └── presentations/                # Review slide decks & team speaking scripts
├── media/
│   ├── photos/                       # Real hardware, OLED & live dashboard photos
│   └── videos/                       # Full assembly & live execution guide MP4s
├── .github/workflows/ci.yml          # Automated tests, lint & PlatformIO build CI
├── Dockerfile & docker-compose.yml   # Containerized Store Hub deployment
├── pyproject.toml                    # Package metadata & pytest/ruff configuration
└── LICENSE                           # MIT License
```

---

## Documentation Index

- **[System Architecture & Math Spec](docs/ARCHITECTURE.md)**
- **[Hardware Wiring, Safety & BOM](hardware/WIRING_AND_BOM.md)**
- **[Step-by-Step Assembly & Calibration Guide](docs/ASSEMBLY_GUIDE.md)**
- **[Commercial Business Case & ROI Playbook](docs/BUSINESS_CASE_AND_ROI.md)**
- **[REST & WebSocket API Reference](docs/API_SPEC.md)**
- **[Execution Videos & Presentation Media](docs/DEMO_AND_MEDIA.md)**

---

## Project Team (KLH Deemed to be University • Section 14, Batch 08)

| Contributor | Role & Engineering Ownership |
|---|---|
| **Datla Harshith Varma** | Team Lead • System Architecture, ESP32 Core & Live Wait-Time Engine |
| **V. Bhargav Krishna** | Hardware Input Lead • Dual IR Gate Detection & Anti-Glitch Counting Logic |
| **Tenugu Pallavi** | Sensing & Calibration Lead • HC-SR04 Ultrasonic Billing Timer & 3.3V Safety |
| **Gangavaram Joshika** | Output & UI Lead • I2C Display Scoreboard, Wi-Fi Dashboard & Deployment |

---

## License

Released under the [MIT License](LICENSE).
