# Hardware Pinout, Electrical Safety & Bill of Materials

![QueueSense Pinout Schematic](./pinout.svg)

---

## 1. Complete Pin Mapping (30-Pin ESP32 DevKit V1)

| Subsystem | Module Pin | ESP32 Target | Voltage | Notes |
|---|---|---|---|---|
| **Entry IR Gate (+1)** | `VCC` | `3V3` Rail | 3.3V | FC-51 active-LOW obstacle sensor |
| | `GND` | Common `GND` | 0V | Shared ground rail |
| | `OUT` | `GPIO 13 (D13)` | 3.3V | 1.5s debounce cooldown |
| **Exit IR Gate (-1)** | `VCC` | `3V3` Rail | 3.3V | Keep ≥ 35 cm from Entry IR |
| | `GND` | Common `GND` | 0V | Shared ground rail |
| | `OUT` | `GPIO 12 (D12)` | 3.3V | *Unplug D12 during sketch flash if boot fails* |
| **Billing Timer (HC-SR04)** | `VCC` | `VIN (+5V)` | 5.0V | Powered directly from USB 5V rail |
| | `GND` | Common `GND` | 0V | Shared ground rail |
| | `TRIG` | `GPIO 5 (D5)` | 3.3V | 10 µs trigger pulse |
| | `ECHO` | `GPIO 18 (D18)` via **1kΩ / 2kΩ Divider** | **3.33V Safe** | Steps down 5V ECHO to protect ESP32 GPIO |
| **0.96" SSD1306 OLED** | `1: GND` | Common `GND` | 0V | Verify pin order on PCB before powering |
| *(I2C Address `0x3C`)* | `2: VCC` | `3V3` Rail | 3.3V | Zero external libraries required |
| | `3: SCL` | `GPIO 22 (D22)` | 3.3V | Hardware I2C Clock (400 kHz) |
| | `4: SDA` | `GPIO 21 (D21)` | 3.3V | Hardware I2C Data |
| **Traffic-Light LEDs** | Yellow `+` | `GPIO 26 (D26)` via `220Ω` | 3.3V | Lit when wait is `6–10 mins` (MODERATE) |
| | Red `+` | `GPIO 25 (D25)` via `220Ω` | 3.3V | Lit when wait is `> 10 mins` (BUSY) |

---

## 2. Electrical Safety: HC-SR04 `5V → 3.3V` Voltage Divider

The HC-SR04 ultrasonic module outputs a **5.0V** TTL pulse on its `ECHO` pin, whereas ESP32 GPIOs are rated for **3.3V** logic. Connecting `ECHO` directly risks over-voltage degradation of the input buffer.

We insert a passive resistive voltage divider between `ECHO` and `GPIO 18`:

$$V_{\text{GPIO18}} = V_{\text{ECHO}} \times \frac{R_2}{R_1 + R_2} = 5.0\text{V} \times \frac{2\,\text{k}\Omega}{1\,\text{k}\Omega + 2\,\text{k}\Omega} = 3.33\text{V}$$

```text
HC-SR04 ECHO (5V) ────[ R1 = 1 kΩ ]────┬────► ESP32 GPIO 18 (3.33V Safe)
                                       │
                                   [ R2 = 2 kΩ ]
                                       │
                                      GND
```

*(Note: Using `1 kΩ` + `1 kΩ` yields `2.50V`, which also safely exceeds the ESP32 `VIH` threshold of `0.75 × 3.3V = 2.475V`, though `1 kΩ / 2 kΩ` provides maximum noise margin at `3.33V`.)*

---

## 3. Bill of Materials & Commercial Unit Economics

| # | Component | Qty | Prototype Cost (INR) | Prototype Cost (USD) | Commercial 50-Lane Bulk (INR/lane) |
|---|---|---|---|---|---|
| 1 | ESP32 DevKit V1 (30-Pin Wi-Fi + BLE MCU) | 1 | ₹420 | ~$5.00 | ₹280 |
| 2 | FC-51 IR Obstacle Avoidance Modules | 2 | ₹110 | ~$1.30 | ₹70 |
| 3 | HC-SR04 Ultrasonic Distance Sensor | 1 | ₹85 | ~$1.00 | ₹55 |
| 4 | 0.96" SSD1306 I2C OLED Display (128×64) | 1 | ₹210 | ~$2.50 | ₹145 |
| 5 | Status LEDs (Yellow + Red) & Resistors (220Ω, 1kΩ, 2kΩ) | 1 set | ₹30 | ~$0.35 | ₹15 |
| 6 | 830-Point Breadboard + Jumper Wire Harness | 1 set | ₹160 | ~$1.90 | ₹90 *(custom PCB)* |
| 7 | 5V 2A USB Power Adapter + Micro-USB Cable | 1 | ₹250 | ~$3.00 | ₹160 |
| 8 | Counter Enclosure / Acrylic or ABS Mount | 1 | ₹180 | ~$2.15 | ₹150 *(injection molded)* |
| | **Total Per Counter Lane** | | **₹1,445 (< ₹2,000)** | **~$17.20** | **~₹965 (~$11.50/lane)** |
