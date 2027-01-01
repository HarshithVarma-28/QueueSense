# Hardware Assembly & Calibration Guide

This guide matches the physical QueueSense kit demonstrated in [QueueSense_Real_Kit_Assembly_Guide.mp4](../media/videos/QueueSense_Real_Kit_Assembly_Guide.mp4).

---

## Step 1 — Pre-Flight Hardware Checks

1. **Solder the 4-Pin OLED Header:** Ensure the 4-pin male header on your 0.96" SSD1306 OLED PCB is cleanly soldered (loose pins cause blank/flickering screens). Peel off the blue protective film.
2. **Verify OLED Pin Order:** Check the silkscreen on your OLED module—most blue PCBs follow **`1: GND, 2: VCC, 3: SCL, 4: SDA`**. **Never swap GND and VCC.**
3. **Breadboard Power Rails:** Confirm whether your breadboard's outer power rails have a center break; bridge across the middle if needed.

---

## Step 2 — Seat the ESP32 & Power Rails

1. Straddle the 30-pin **ESP32 DevKit V1** across the center valley groove of the breadboard with the Micro-USB port facing the edge for easy access.
2. Connect **ESP32 `3V3`** → **Top Rail (`+3.3V`)** (powers both IR sensors and the OLED).
3. Connect **ESP32 `GND`** → **Bottom Rail (`Common GND`)**.
4. Leave **ESP32 `VIN (+5V)`** reserved for the HC-SR04 Ultrasonic sensor's `VCC` pin.

---

## Step 3 — Wire & Tune the Dual FC-51 IR Gates

| Gate | VCC | GND | OUT |
|---|---|---|---|
| **Entry IR (+1)** | Top `3.3V` Rail | Bottom `GND` Rail | **`GPIO 13 (D13)`** |
| **Exit IR (-1)** | Top `3.3V` Rail | Bottom `GND` Rail | **`GPIO 12 (D12)`** |

**Calibration Tips:**
- Place Entry and Exit IR modules **at least 35 cm apart** so one shopper never breaks both beams simultaneously.
- Use a small screwdriver to turn the blue potentiometer slowly until the green obstacle LED lights up only when your hand is **15–20 cm** away (matching your lane width).
- **Upload Tip for `GPIO 12`:** `GPIO 12` is an ESP32 boot-strapping pin. If Arduino IDE fails to upload while `D12` is connected, temporarily unplug the `D12` jumper, click Upload, and plug it back in afterward.

---

## Step 4 — Wire the HC-SR04 + 1kΩ / 2kΩ Safety Divider

1. **HC-SR04 `VCC`** → ESP32 **`VIN (+5V)`**
2. **HC-SR04 `GND`** → Bottom **`GND` Rail**
3. **HC-SR04 `TRIG`** → ESP32 **`GPIO 5 (D5)`**
4. **HC-SR04 `ECHO` (5V output)** → `1 kΩ` resistor → **`GPIO 18 (D18)`** → `2 kΩ` resistor → **`GND` Rail**

Aim the two ultrasonic transducers directly toward where the customer stands at the billing desk (`≤ 80 cm`).

---

## Step 5 — Wire the 0.96" I2C OLED & Traffic-Light LEDs

- **OLED:** `GND → GND`, `VCC → 3.3V`, `SCL → GPIO 22 (D22)`, `SDA → GPIO 21 (D21)`.
- **Yellow LED (`MODERATE: 6–10m`):** Long leg (`+`) → `220 Ω` resistor → **`GPIO 26 (D26)`**; short leg (`-`) → `GND`.
- **Red LED (`BUSY: >10m`):** Long leg (`+`) → `220 Ω` resistor → **`GPIO 25 (D25)`**; short leg (`-`) → `GND`.

---

## Step 6 — Flash Firmware & Build the Demo Checkout Lane

1. Flash [`firmware/QueueSense/QueueSense.ino`](../firmware/QueueSense/QueueSense.ino) (`Tools → Board → ESP32 Dev Module`, Serial Monitor `115200` baud).
2. Confirm Serial output prints:
   ```text
   [DISPLAY] 0.96" SSD1306 OLED detected at 0x3C
   [WIFI] SoftAP 'QueueSense-KLH-B08' ready at http://192.168.4.1
   ```
3. Mount the Entry IR (`ENTRY +1`), center HC-SR04 (`BILLING DESK`), and Exit IR (`EXIT -1`) cleanly onto a mini cardboard checkout rig or retail counter enclosure so wires stay hidden and viewers immediately see both the OLED and smartphone dashboard update together.
