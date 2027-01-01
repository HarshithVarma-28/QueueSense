<div align="center">

![QueueSense Banner](media/banner.svg)

<br />

[![CI](https://img.shields.io/github/actions/workflow/status/HarshithVarma-28/QueueSense/ci.yml?branch=main&label=CI%20Tests&logo=github-actions&style=for-the-badge)](.github/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/HarshithVarma-28/QueueSense?label=Download%20App&logo=github&color=818cf8&style=for-the-badge)](https://github.com/HarshithVarma-28/QueueSense/releases)
[![Windows](https://img.shields.io/badge/Windows-10%20%2F%2011%20x64-0078D4?logo=windows&logoColor=white&style=for-the-badge)](https://github.com/HarshithVarma-28/QueueSense/releases)
[![macOS](https://img.shields.io/badge/macOS-Apple%20Silicon-111827?logo=apple&logoColor=white&style=for-the-badge)](https://github.com/HarshithVarma-28/QueueSense/releases)
[![GHCR](https://img.shields.io/badge/Docker-GHCR%20Multi--Arch-2496ED?logo=docker&logoColor=white&style=for-the-badge)](https://github.com/HarshithVarma-28/QueueSense/pkgs/container/queuesense-hub)
[![License: MIT](https://img.shields.io/badge/License-MIT-34d399?style=for-the-badge)](LICENSE)

<p>
  <a href="#-download--run-choose-your-platform">Download App</a> •
  <a href="#-real-hardware--live-demo">Live Demo &amp; Videos</a> •
  <a href="#-built-for-businesses-use-cases--roi">Business ROI</a> •
  <a href="#-system-architecture">Architecture</a> •
  <a href="#-hardware-wiring--safety">Hardware Pinout</a> •
  <a href="#-faq--first-run-tips">FAQ</a>
</p>

</div>

---

## 💡 Why QueueSense Exists

Shoppers never abandon a checkout line because they hate paying—they walk out because **waiting time is invisible**. Two overflowing monthly grocery carts take three times longer than five students buying one coffee, yet shoppers guess blindly by headcount:

- **Walk-Out Revenue Loss:** Impatient customers abandon baskets during lunch rushes and weekend peaks.
- **Uneven Counter Crowds:** One lane jams at `14+ minutes` while the lane right next to it sits half empty.
- **Zero Staffing Visibility:** Managers discover bottlenecks *after* lines spill into the aisles.

**QueueSense** turns every checkout lane into a **live traffic-light scoreboard** (`FAST` • `MODERATE` • `BUSY`) for **under ₹1,500 (~$18) per counter**—complete with **ESP32 edge firmware**, a **cross-platform Desktop Studio for Windows & macOS** with **USB Plug & Play**, and a **Multi-Lane Store Hub**.

---

## 🚀 Download & Run (Choose Your Platform)

> **Visit [GitHub Releases](https://github.com/HarshithVarma-28/QueueSense/releases) and pick the file matching your computer:**

| Platform | File to Download | How to Use |
|---|---|---|
| 🪟 **Windows 10 / 11** *(Recommended)* | **`QueueSense-Windows-x64-Installer.exe`** | Run the setup wizard → adds **Start Menu** & **Desktop** shortcuts automatically |
| 🪟 **Windows 10 / 11** *(Portable)* | **`QueueSense-Windows-x64-Portable.exe`** | Zero-install single `.exe` → double-click, plug USB, or click **⬇ Install to PC** inside |
| 🍎 **macOS** *(Apple Silicon M1–M4)* | **`QueueSense-macOS-AppleSilicon.dmg`** | Open `.dmg` and drag **QueueSense Studio** into **Applications** *(or use `.zip`)* |
| 🔌 **ESP32 Hardware Kit** | **`QueueSense-ESP32-Firmware-Kit.zip`** | Flash `QueueSense/QueueSense.ino` via Arduino IDE or PlatformIO |
| 🐳 **Docker** *(Server / Raspberry Pi)* | [GitHub Packages (GHCR)](https://github.com/HarshithVarma-28/QueueSense/pkgs/container/queuesense-hub) | `docker pull ghcr.io/harshithvarma-28/queuesense-hub:latest` |
| 🐍 **Python CLI** *(Any OS)* | Source / Wheel (`pip`) | `pip install "git+https://github.com/HarshithVarma-28/QueueSense.git"` → `queuesense-desktop` |

### What You Get Inside QueueSense Studio (Windows & macOS)

- **🔌 USB Plug & Play Hardware Twin:** Plug in your ESP32 via USB—auto-detects the COM/Serial port at `115200` baud, mirrors the `0.96"` OLED live, displays the HC-SR04 Ultrasonic distance radar (`80 cm` trigger), and lets you test `+1 / -1 / Calibrate / Reset` over USB *(plus a **Virtual USB Demo** if no board is plugged in yet)*.
- **🏬 Multi-Lane Store Command Center:** Merges your USB-connected ESP32 lane alongside store counters with live `1 Hz` WebSocket charts, fastest-lane routing, and SLA alerts.
- **📺 Customer Entrance Signage (`/kiosk`):** Fullscreen zero-clutter scoreboard for store entrance TVs/tablets.
- **✨ Business ROI Studio:** Interactive calculator for prevented walkouts, monthly recovered revenue, and hardware payback days.
- **🎬 Offline Blueprint, Videos & Code Vault:** Embedded hardware schematic, real photos, **both execution videos**, full documentation guides, and **1-click `QueueSense.ino` download**.
- **⌨️ Arc-Inspired Spatial UI:** Frosted-glass layout, **Obsidian Aura (Dark)** & **Porcelain Aura (Light)** themes, collapsible sidebar (`Cmd+\` / `Ctrl+\`), and **Command Palette (`Cmd+K` / `Ctrl+K`)**.

---

## 📸 Real Hardware & Live Demo

| 1. Breadboard Assembly | 2. Enclosed Counter Unit (Live OLED) | 3. Live ESP32 Web UI (`192.168.4.1`) |
| :---: | :---: | :---: |
| ![Breadboard Assembly](media/photos/breadboard_assembly.jpg) | ![Enclosed Prototype OLED](media/photos/enclosed_prototype_oled.jpg) | ![Live Web Dashboard](media/photos/live_web_dashboard.jpg) |
| ESP32 DevKit V1 + Dual FC-51 IR Gates + HC-SR04 + 0.96" SSD1306 OLED + Status LEDs | Live OLED readout (`WAIT: 0M`, `IN LINE: 0 [FAST]`, `AVG: 2.0M DESK: FREE`) + LEDs | Zero-internet SoftAP (`QueueSense-KLH-B08`) auto-refreshing every 1 second |

### 🎬 Full Execution & Assembly Videos

| Video | What It Covers | File |
|---|---|---|
| **Real-Kit Hardware Assembly & Execution** | Pin-by-pin ESP32 wiring, OLED header soldering, `1kΩ/2kΩ` safety divider, flashing, cardboard rig | [`QueueSense_Real_Kit_Assembly_Guide.mp4`](media/videos/QueueSense_Real_Kit_Assembly_Guide.mp4) |
| **System Walkthrough & Live Demo** | End-to-end architecture, IR anti-glitch demo, ultrasonic billing timer & presentation flow | [`QueueSense_Assembly_and_Presentation_Guide.mp4`](media/videos/QueueSense_Assembly_and_Presentation_Guide.mp4) |

> Slide decks (`B08.pptx`, `QueueSense_B08_Presentation.pptx`) and speaking scripts live in [`docs/presentations/`](docs/presentations) and [`docs/DEMO_AND_MEDIA.md`](docs/DEMO_AND_MEDIA.md).

---

## 💼 Built for Businesses: Use Cases & ROI

QueueSense delivers the counter intelligence of `₹50,000+` camera analytics systems at **1/30th the cost**, with **zero privacy concerns** (no cameras, no PII—pure IR & sound pulses).

| Industry | Pain Point Solved | Commercial Impact |
|---|---|---|
| **🛒 Supermarkets & Hypermarkets** | Shoppers trapped behind huge carts while express counters sit idle | Self-balancing lanes, fewer abandoned baskets, clear entrance signage |
| **🍽️ Campus Canteens & QSRs** | 12:30 PM lunch-rush spikes & students walking away | Live wait checks from phones before walking over; faster counter turnover |
| **🏥 Clinics, Pharmacies & Labs** | Anxious patients crowding reception asking *"How much longer?"* | Calm waiting areas driven by real consultation/billing pace |
| **🏦 Banks & Service Desks** | Complex requests blocking quick inquiries on adjacent desks | Automated `>10 min` SLA alerts tell managers when to open an express desk |

> **4-Lane ROI Snapshot** (`600` daily shoppers, `₹450` avg basket, `8%` peak walkout rate, `35%` recovery):
> **₹5,780 (~$69)** total hardware CapEx → **~₹2,26,800/month** recovered revenue → **Payback in < 1 day**.
> See the full model in [`docs/BUSINESS_CASE_AND_ROI.md`](docs/BUSINESS_CASE_AND_ROI.md).

---

## 🏗 System Architecture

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
        AP["SoftAP Web UI (192.168.4.1)<br/>+ USB Serial JSON (115200)"]
    end

    subgraph HUB["4. DESKTOP STUDIO & STORE HUB"]
        APP["Windows & macOS Desktop App<br/>USB Digital Twin • Cmd/Ctrl+K"]
        API["FastAPI + 1 Hz WebSocket Hub<br/>SQLite • Load Balancer • ROI"]
        KIOSK["Entrance Signage (/kiosk)"]
        API --> APP
        API --> KIOSK
    end

    IR1 --> FSM
    IR2 --> FSM
    US --> FSM
    MATH --> OLED
    MATH --> LED
    MATH --> AP
    AP -. "USB Serial / HTTP Telemetry" .-> API
```

---

## 🔌 Hardware Wiring & Safety

![QueueSense Hardware Pinout](hardware/pinout.svg)

- **BOM Cost:** `₹1,445` (`~$17.20`) single-unit prototype (`~₹965` / `~$11.50` per lane in 50-unit bulk).
- **3.3V GPIO Protection:** HC-SR04 `ECHO` (`5V`) is stepped down cleanly to `3.33V` via a `1 kΩ / 2 kΩ` resistive divider on `GPIO 18`.
- **Full Pin Table, Divider Math & Wokwi Sim:** [`hardware/WIRING_AND_BOM.md`](hardware/WIRING_AND_BOM.md) • [`simulation/diagram.json`](simulation/diagram.json) • [`docs/ASSEMBLY_GUIDE.md`](docs/ASSEMBLY_GUIDE.md).

---

## 🧑‍💻 Developer Quick Start (Run From Source)

```bash
# 1. Install dependencies & run the test suite (13/13 tests)
pip install -r requirements-dev.txt
python -m unittest discover -s tests -v

# 2. Launch the Store Hub (http://127.0.0.1:8000) or Desktop Studio
python run_hub.py
# Or launch the native Desktop Studio window:
python desktop/QueueSenseDesktop.py

# 3. Flash ESP32 via PlatformIO (or Arduino IDE)
pio run -d firmware -t upload
```

---

## ❓ FAQ & First-Run Tips

<details>
<summary><b>Windows SmartScreen or macOS Gatekeeper shows an unsigned-app notice on first open</b></summary>
Because open-source community builds are not signed with a paid EV certificate yet:
- **Windows:** Click **More info** → **Run anyway**.
- **macOS:** **Right-click** `QueueSense Studio.app` → **Open** → **Open** (only needed once).
</details>

<details>
<summary><b>My ESP32 is plugged in via USB—why doesn't a COM port appear?</b></summary>
Install the standard USB-UART driver for your ESP32 board (Silicon Labs **CP210x** or WCH **CH340**), use a data-capable Micro-USB/USB-C cable (not charge-only), and click **Scan Ports** inside the USB popover. You can also test everything immediately via **Virtual USB Demo**.
</details>

<details>
<summary><b>Arduino IDE upload hangs while uploading QueueSense.ino</b></summary>
`GPIO 12 (D12)` is an ESP32 boot-strapping pin connected to the Exit IR sensor. Temporarily unplug the `D12` jumper wire during upload, then plug it back in once flashing completes.
</details>

---

## 📁 Repository Structure & Documentation

| Path | Purpose |
|---|---|
| [`firmware/QueueSense/QueueSense.ino`](firmware/QueueSense/QueueSense.ino) | Zero-dependency ESP32 firmware (SSD1306 OLED, IR FSM, HC-SR04, SoftAP, USB JSON) |
| [`backend/queuesense_hub/`](backend/queuesense_hub) | FastAPI + WebSocket hub, USB serial bridge, SQLite store, simulator & ROI engine |
| [`desktop/`](desktop) | Cross-platform Windows & macOS Desktop Studio launcher, icon & PyInstaller spec |
| [`dashboard/`](dashboard) | Arc-inspired Desktop Studio (`desktop.html`), Store Hub (`index.html`), Kiosk (`kiosk.html`) |
| [`releases/`](releases) | Windows Inno Setup installer (`.iss`), build scripts & release guide |
| [`packages/`](packages) | Python wheel/sdist & ESP32 firmware ZIP packaging scripts |
| [`simulation/`](simulation) | Wokwi circuit diagram & forwarding configuration |
| [`tests/`](tests) | Unit & FastAPI/WebSocket/USB integration tests |
| [`docs/`](docs) | [`ARCHITECTURE.md`](docs/ARCHITECTURE.md) • [`ASSEMBLY_GUIDE.md`](docs/ASSEMBLY_GUIDE.md) • [`BUSINESS_CASE_AND_ROI.md`](docs/BUSINESS_CASE_AND_ROI.md) • [`API_SPEC.md`](docs/API_SPEC.md) • [`DEMO_AND_MEDIA.md`](docs/DEMO_AND_MEDIA.md) |

---

## 👥 Project Team (KLH Deemed to be University • Section 14, Batch 08)

| Contributor | Role & Engineering Ownership |
|---|---|
| **Datla Harshith Varma** | Team Lead • System Architecture, ESP32 Core & Live Wait-Time Engine |
| **V. Bhargav Krishna** | Hardware Input Lead • Dual IR Gate Detection & Anti-Glitch Counting Logic |
| **Tenugu Pallavi** | Sensing & Calibration Lead • HC-SR04 Ultrasonic Billing Timer & 3.3V Safety |
| **Gangavaram Joshika** | Output & UI Lead • I2C Display Scoreboard, Wi-Fi Dashboard & Deployment |

---

<div align="center">

Released under the [MIT License](LICENSE) • Built with ❤️ for faster queues everywhere.

</div>
