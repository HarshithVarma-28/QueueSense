/*
 * QueueSense — "Know Your Wait Before You Stand!"
 * Real-Time Edge Queue Monitoring & Wait-Time Estimation Firmware
 *
 * Target MCU   : ESP32 DevKit V1 (ESP-WROOM-32, 30-Pin)
 * Architecture : Zero-external-library embedded firmware
 *                - Dual FC-51 IR Obstacle Gates (Entry +1 / Exit -1, 1.5s debounce)
 *                - HC-SR04 Ultrasonic Desk Timer (3-sample hysteresis <= 80 cm, 1k/2k divider)
 *                - Built-in SSD1306 128x64 I2C OLED Driver (0x3C, no external libs needed)
 *                - Traffic-Light Status LEDs (Green/Fast, Yellow/Moderate, Red/Busy)
 *                - Embedded SoftAP Web Server (192.168.4.1) + JSON REST API
 *                - Optional Station-Mode Telemetry Push to QueueSense Multi-Lane Hub
 */

#include <Arduino.h>
#include <Wire.h>
#include <WiFi.h>
#include <WebServer.h>
#include <HTTPClient.h>
#include <math.h>

// ============================================================================
// 1. HARDWARE PINOUT CONFIGURATION (Matches Kit Schematic & Assembly Guide)
// ============================================================================
constexpr uint8_t PIN_IR_ENTRY   = 13;  // D13: Entry IR Gate (+1, active LOW)
constexpr uint8_t PIN_IR_EXIT    = 12;  // D12: Exit IR Gate (-1, active LOW; unplug if boot upload blocks)
constexpr uint8_t PIN_US_TRIG    = 5;   // D5 : HC-SR04 Trigger
constexpr uint8_t PIN_US_ECHO    = 18;  // D18: HC-SR04 Echo (via 1k / 2k 5V->3.3V divider)
constexpr uint8_t PIN_LED_RED    = 25;  // D25: Busy / Crowded LED (> 10 mins)
constexpr uint8_t PIN_LED_YELLOW = 26;  // D26: Moderate Wait LED (6-10 mins)
constexpr uint8_t PIN_I2C_SDA    = 21;  // D21: SSD1306 OLED SDA
constexpr uint8_t PIN_I2C_SCL    = 22;  // D22: SSD1306 OLED SCL
constexpr uint8_t OLED_I2C_ADDR  = 0x3C;

// ============================================================================
// 2. NETWORK & CALIBRATION PARAMETERS
// ============================================================================
const char* AP_SSID            = "QueueSense-KLH-B08";
const char* AP_PASS            = "queuesense";
const char* LANE_ID            = "LANE-01";
const char* LANE_LABEL         = "KLH B08";

// Optional Multi-Lane Hub Telemetry Sync (set HUB_SYNC_ENABLED = true for store network)
constexpr bool HUB_SYNC_ENABLED = false;
const char* STA_SSID            = "YOUR_STORE_WIFI_SSID";
const char* STA_PASS            = "YOUR_STORE_WIFI_PASSWORD";
const char* HUB_TELEMETRY_URL   = "http://192.168.1.100:8000/api/v1/telemetry";

// Sensor & Queue Math Tuning
constexpr unsigned long IR_COOLDOWN_MS          = 1500UL;   // 1.5s anti-glitch debounce
constexpr unsigned long US_POLL_INTERVAL_MS     = 250UL;    // 4 Hz ultrasonic sampling
constexpr float         DESK_THRESHOLD_CM       = 80.0f;    // Shopper present if <= 80 cm
constexpr uint8_t       DESK_STEADY_SAMPLES     = 3;        // 3 steady readings to switch state
constexpr float         MIN_VALID_BILL_SEC      = 5.0f;     // Ignore brief hand waves < 5s
constexpr float         MAX_VALID_BILL_SEC      = 900.0f;   // Cap single session at 15 mins
constexpr float         EWMA_ALPHA              = 0.30f;    // Rolling billing speed smoothing
constexpr float         DEFAULT_AVG_BILL_MIN    = 2.0f;     // Initial baseline (2.0 min/person)
constexpr float         FAST_WAIT_MAX_MIN       = 5.0f;     // 0-5 min -> FAST
constexpr float         MOD_WAIT_MAX_MIN        = 10.0f;    // 6-10 min -> MODERATE; >10 -> BUSY

// ============================================================================
// 3. RUNTIME STATE
// ============================================================================
WebServer server(80);

struct QueueState {
  int           queueCount       = 0;
  float         avgBillingMin    = DEFAULT_AVG_BILL_MIN;
  float         estimatedWaitMin = 0.0f;
  bool          deskBusy         = false;
  float         lastDistanceCm   = 999.0f;
  uint32_t      totalServed      = 0;
  String        lastEvent        = "System initialized";
  unsigned long lastEntryMs      = 0;
  unsigned long lastExitMs       = 0;
  bool          prevEntryLow     = false;
  bool          prevExitLow      = false;
  uint8_t       busyConsecutive  = 0;
  uint8_t       freeConsecutive  = 0;
  unsigned long deskStartMs      = 0;
  bool          oledPresent      = false;
} state;

unsigned long lastUsPollMs    = 0;
unsigned long lastOledDrawMs  = 0;
unsigned long lastHubPushMs   = 0;

// ============================================================================
// 4. ZERO-DEPENDENCY SSD1306 128x64 I2C OLED DRIVER + 5x7 FONT
// ============================================================================
uint8_t oledBuffer[128 * 8];  // 1024-byte framebuffer

// Compact 5x7 ASCII font (characters 0x20..0x5F: space through underscore)
static const uint8_t FONT5X7[][5] PROGMEM = {
  {0x00,0x00,0x00,0x00,0x00}, // ' ' 0x20
  {0x00,0x00,0x5F,0x00,0x00}, // '!'
  {0x00,0x07,0x00,0x07,0x00}, // '"'
  {0x14,0x7F,0x14,0x7F,0x14}, // '#'
  {0x24,0x2A,0x7F,0x2A,0x12}, // '$'
  {0x23,0x13,0x08,0x64,0x62}, // '%'
  {0x36,0x49,0x55,0x22,0x50}, // '&'
  {0x00,0x05,0x03,0x00,0x00}, // '''
  {0x00,0x1C,0x22,0x41,0x00}, // '('
  {0x00,0x41,0x22,0x1C,0x00}, // ')'
  {0x14,0x08,0x3E,0x08,0x14}, // '*'
  {0x08,0x08,0x3E,0x08,0x08}, // '+'
  {0x00,0x50,0x30,0x00,0x00}, // ','
  {0x08,0x08,0x08,0x08,0x08}, // '-'
  {0x00,0x60,0x60,0x00,0x00}, // '.'
  {0x20,0x10,0x08,0x04,0x02}, // '/'
  {0x3E,0x51,0x49,0x45,0x3E}, // '0'
  {0x00,0x42,0x7F,0x40,0x00}, // '1'
  {0x42,0x61,0x51,0x49,0x46}, // '2'
  {0x21,0x41,0x45,0x4B,0x31}, // '3'
  {0x18,0x14,0x12,0x7F,0x10}, // '4'
  {0x27,0x45,0x45,0x45,0x39}, // '5'
  {0x3C,0x4A,0x49,0x49,0x30}, // '6'
  {0x01,0x71,0x09,0x05,0x03}, // '7'
  {0x36,0x49,0x49,0x49,0x36}, // '8'
  {0x06,0x49,0x49,0x29,0x1E}, // '9'
  {0x00,0x36,0x36,0x00,0x00}, // ':'
  {0x00,0x56,0x36,0x00,0x00}, // ';'
  {0x08,0x14,0x22,0x41,0x00}, // '<'
  {0x14,0x14,0x14,0x14,0x14}, // '='
  {0x00,0x41,0x22,0x14,0x08}, // '>'
  {0x02,0x01,0x51,0x09,0x06}, // '?'
  {0x32,0x49,0x79,0x41,0x3E}, // '@'
  {0x7E,0x11,0x11,0x11,0x7E}, // 'A'
  {0x7F,0x49,0x49,0x49,0x36}, // 'B'
  {0x3E,0x41,0x41,0x41,0x22}, // 'C'
  {0x7F,0x41,0x41,0x22,0x1C}, // 'D'
  {0x7F,0x49,0x49,0x49,0x41}, // 'E'
  {0x7F,0x09,0x09,0x09,0x01}, // 'F'
  {0x3E,0x41,0x49,0x49,0x7A}, // 'G'
  {0x7F,0x08,0x08,0x08,0x7F}, // 'H'
  {0x00,0x41,0x7F,0x41,0x00}, // 'I'
  {0x20,0x40,0x41,0x3F,0x01}, // 'J'
  {0x7F,0x08,0x14,0x22,0x41}, // 'K'
  {0x7F,0x40,0x40,0x40,0x40}, // 'L'
  {0x7F,0x02,0x0C,0x02,0x7F}, // 'M'
  {0x7F,0x04,0x08,0x10,0x7F}, // 'N'
  {0x3E,0x41,0x41,0x41,0x3E}, // 'O'
  {0x7F,0x09,0x09,0x09,0x06}, // 'P'
  {0x3E,0x41,0x51,0x21,0x5E}, // 'Q'
  {0x7F,0x09,0x19,0x29,0x46}, // 'R'
  {0x46,0x49,0x49,0x49,0x31}, // 'S'
  {0x01,0x01,0x7F,0x01,0x01}, // 'T'
  {0x3F,0x40,0x40,0x40,0x3F}, // 'U'
  {0x1F,0x20,0x40,0x20,0x1F}, // 'V'
  {0x3F,0x40,0x38,0x40,0x3F}, // 'W'
  {0x63,0x14,0x08,0x14,0x63}, // 'X'
  {0x07,0x08,0x70,0x08,0x07}, // 'Y'
  {0x61,0x51,0x49,0x45,0x43}, // 'Z'
  {0x00,0x7F,0x41,0x41,0x00}, // '['
  {0x02,0x04,0x08,0x10,0x20}, // '\'
  {0x00,0x41,0x41,0x7F,0x00}, // ']'
  {0x04,0x02,0x01,0x02,0x04}, // '^'
  {0x40,0x40,0x40,0x40,0x40}  // '_'
};

void oledCmd(uint8_t cmd) {
  Wire.beginTransmission(OLED_I2C_ADDR);
  Wire.write(0x00);
  Wire.write(cmd);
  Wire.endTransmission();
}

bool oledInit() {
  Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL);
  Wire.setClock(400000);
  Wire.beginTransmission(OLED_I2C_ADDR);
  if (Wire.endTransmission() != 0) {
    return false;
  }

  static const uint8_t initSeq[] = {
    0xAE, 0xD5, 0x80, 0xA8, 0x3F, 0xD3, 0x00, 0x40,
    0x8D, 0x14, 0x20, 0x00, 0xA1, 0xC8, 0xDA, 0x12,
    0x81, 0xCF, 0xD9, 0xF1, 0xDB, 0x40, 0xA4, 0xA6, 0xAF
  };
  for (uint8_t c : initSeq) {
    oledCmd(c);
  }
  memset(oledBuffer, 0, sizeof(oledBuffer));
  return true;
}

void oledSetPixel(int x, int y, bool on) {
  if (x < 0 || x >= 128 || y < 0 || y >= 64) return;
  uint16_t idx = x + (y / 8) * 128;
  uint8_t mask = 1 << (y & 7);
  if (on) oledBuffer[idx] |= mask;
  else    oledBuffer[idx] &= ~mask;
}

void oledDrawChar(int x, int y, char ch, uint8_t scale) {
  if (ch >= 'a' && ch <= 'z') ch -= 32;  // Uppercase normalization
  if (ch < 0x20 || ch > 0x5F) ch = ' ';
  uint8_t idx = ch - 0x20;
  for (int col = 0; col < 5; col++) {
    uint8_t bits = pgm_read_byte(&FONT5X7[idx][col]);
    for (int row = 0; row < 7; row++) {
      bool lit = (bits >> row) & 0x01;
      if (lit) {
        for (uint8_t sx = 0; sx < scale; sx++) {
          for (uint8_t sy = 0; sy < scale; sy++) {
            oledSetPixel(x + col * scale + sx, y + row * scale + sy, true);
          }
        }
      }
    }
  }
}

void oledDrawText(int x, int y, const String& text, uint8_t scale = 1) {
  int cursorX = x;
  for (size_t i = 0; i < text.length(); i++) {
    oledDrawChar(cursorX, y, text[i], scale);
    cursorX += 6 * scale;
  }
}

void oledDrawHLine(int y) {
  for (int x = 0; x < 128; x++) oledSetPixel(x, y, true);
}

void oledFlush() {
  if (!state.oledPresent) return;
  oledCmd(0x21); oledCmd(0); oledCmd(127);
  oledCmd(0x22); oledCmd(0); oledCmd(7);
  for (uint16_t i = 0; i < sizeof(oledBuffer); i += 16) {
    Wire.beginTransmission(OLED_I2C_ADDR);
    Wire.write(0x40);
    for (uint8_t j = 0; j < 16; j++) {
      Wire.write(oledBuffer[i + j]);
    }
    Wire.endTransmission();
  }
}

// ============================================================================
// 5. QUEUE MATH, STATUS BAND & LED OUTPUT
// ============================================================================
String getStatusBand() {
  if (state.estimatedWaitMin <= FAST_WAIT_MAX_MIN) return "FAST";
  if (state.estimatedWaitMin <= MOD_WAIT_MAX_MIN)  return "MODERATE";
  return "BUSY";
}

String getShortBadge() {
  if (state.estimatedWaitMin <= FAST_WAIT_MAX_MIN) return "FAST";
  if (state.estimatedWaitMin <= MOD_WAIT_MAX_MIN)  return "MOD";
  return "BUSY";
}

void updateQueueEstimatesAndLEDs() {
  state.estimatedWaitMin = static_cast<float>(state.queueCount) * state.avgBillingMin;

  if (state.estimatedWaitMin <= FAST_WAIT_MAX_MIN) {
    digitalWrite(PIN_LED_YELLOW, LOW);
    digitalWrite(PIN_LED_RED, LOW);
  } else if (state.estimatedWaitMin <= MOD_WAIT_MAX_MIN) {
    digitalWrite(PIN_LED_YELLOW, HIGH);
    digitalWrite(PIN_LED_RED, LOW);
  } else {
    digitalWrite(PIN_LED_YELLOW, LOW);
    digitalWrite(PIN_LED_RED, HIGH);
  }
}

void renderOLED() {
  if (!state.oledPresent) return;
  memset(oledBuffer, 0, sizeof(oledBuffer));

  // Yellow top band (y = 0..15)
  oledDrawText(2, 4, String("QUEUESENSE  ") + LANE_LABEL, 1);
  oledDrawHLine(14);

  // Blue main scoreboard (y = 16..63)
  int waitRounded = static_cast<int>(roundf(state.estimatedWaitMin));
  oledDrawText(2, 18, String("WAIT: ") + String(waitRounded) + "M", 2);
  oledDrawHLine(35);

  String line3 = "IN LINE:" + String(state.queueCount) + " [" + getShortBadge() + "]";
  oledDrawText(2, 40, line3, 1);

  char avgBuf[8];
  dtostrf(state.avgBillingMin, 3, 1, avgBuf);
  String deskStr = state.deskBusy ? "BUSY" : "FREE";
  String line4 = String("AVG:") + String(avgBuf) + "M DESK:" + deskStr;
  oledDrawText(2, 52, line4, 1);

  oledFlush();
}

// ============================================================================
// 6. SENSOR PROCESSING (DUAL IR GATES + HC-SR04 ULTRASONIC)
// ============================================================================
void recordShopperEntry(const char* source) {
  state.queueCount++;
  state.lastEvent = String("+1 Entry (") + source + ")";
  updateQueueEstimatesAndLEDs();
  renderOLED();
  Serial.printf("[QUEUE] %s -> count=%d, wait=%.1f min\n",
                state.lastEvent.c_str(), state.queueCount, state.estimatedWaitMin);
}

void recordShopperExit(const char* source) {
  if (state.queueCount > 0) {
    state.queueCount--;
  }
  state.totalServed++;
  state.lastEvent = String("-1 Exit (") + source + ")";
  updateQueueEstimatesAndLEDs();
  renderOLED();
  Serial.printf("[QUEUE] %s -> count=%d, served=%lu, wait=%.1f min\n",
                state.lastEvent.c_str(), state.queueCount,
                static_cast<unsigned long>(state.totalServed), state.estimatedWaitMin);
}

void pollIRGates(unsigned long now) {
  bool entryLow = (digitalRead(PIN_IR_ENTRY) == LOW);
  bool exitLow  = (digitalRead(PIN_IR_EXIT)  == LOW);

  // Rising edge into beam (HIGH -> LOW) + 1.5s anti-glitch cooldown
  if (entryLow && !state.prevEntryLow && (now - state.lastEntryMs >= IR_COOLDOWN_MS)) {
    state.lastEntryMs = now;
    recordShopperEntry("IR Gate");
  }
  if (exitLow && !state.prevExitLow && (now - state.lastExitMs >= IR_COOLDOWN_MS)) {
    state.lastExitMs = now;
    recordShopperExit("IR Gate");
  }

  state.prevEntryLow = entryLow;
  state.prevExitLow  = exitLow;
}

float readUltrasonicCm() {
  digitalWrite(PIN_US_TRIG, LOW);
  delayMicroseconds(2);
  digitalWrite(PIN_US_TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(PIN_US_TRIG, LOW);

  // 25 ms timeout (~4.2m max range) keeps loop responsive
  unsigned long durationUs = pulseIn(PIN_US_ECHO, HIGH, 25000UL);
  if (durationUs == 0) return 999.0f;
  return (durationUs * 0.0343f) * 0.5f;
}

void pollUltrasonicTimer(unsigned long now) {
  float dist = readUltrasonicCm();
  state.lastDistanceCm = dist;
  bool present = (dist > 2.0f && dist <= DESK_THRESHOLD_CM);

  if (present) {
    state.busyConsecutive++;
    state.freeConsecutive = 0;
    if (!state.deskBusy && state.busyConsecutive >= DESK_STEADY_SAMPLES) {
      state.deskBusy = true;
      state.deskStartMs = now;
      state.lastEvent = "Billing desk BUSY (timer started)";
      Serial.printf("[US] Desk BUSY (dist=%.1f cm)\n", dist);
      renderOLED();
    }
  } else {
    state.freeConsecutive++;
    state.busyConsecutive = 0;
    if (state.deskBusy && state.freeConsecutive >= DESK_STEADY_SAMPLES) {
      state.deskBusy = false;
      float elapsedSec = (now - state.deskStartMs) / 1000.0f;
      if (elapsedSec >= MIN_VALID_BILL_SEC && elapsedSec <= MAX_VALID_BILL_SEC) {
        float measuredMin = elapsedSec / 60.0f;
        state.avgBillingMin = (1.0f - EWMA_ALPHA) * state.avgBillingMin + EWMA_ALPHA * measuredMin;
        if (state.avgBillingMin < 0.3f) state.avgBillingMin = 0.3f;
        if (state.avgBillingMin > 15.0f) state.avgBillingMin = 15.0f;
        state.lastEvent = String("Desk FREE (service ") + String(measuredMin, 2) + "m)";
      } else {
        state.lastEvent = "Desk FREE (brief presence ignored)";
      }
      updateQueueEstimatesAndLEDs();
      renderOLED();
      Serial.printf("[US] Desk FREE -> avg=%.2f min, wait=%.1f min\n",
                    state.avgBillingMin, state.estimatedWaitMin);
    }
  }
}

// ============================================================================
// 7. EMBEDDED WEB DASHBOARD & REST API
// ============================================================================
static const char DASHBOARD_HTML[] PROGMEM = R"rawliteral(
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>QueueSense Live Wait Time Board</title>
<style>
  :root{--bg:#0b1120;--card:#131c31;--border:#24324d;--text:#f8fafc;--muted:#94a3b8;--cyan:#2dd4bf;--blue:#0ea5e9;--green:#22c55e;--amber:#f97316;--red:#ef4444}
  *{box-sizing:border-box;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}
  body{margin:0;background:radial-gradient(circle at top,#142038,var(--bg));color:var(--text);min-height:100vh;display:flex;justify-content:center;padding:24px 16px}
  .wrap{width:100%;max-width:560px;display:flex;flex-direction:column;gap:14px}
  .hero{background:linear-gradient(120deg,#dc2626 0%,#0d9488 55%,#14b8a6 100%);border-radius:14px;padding:18px 20px;box-shadow:0 10px 25px rgba(0,0,0,.35)}
  .hero-kicker{font-size:11px;font-weight:700;letter-spacing:.08em;opacity:.92}
  .hero h1{margin:4px 0 4px;font-size:28px;font-weight:800}
  .hero p{margin:0;font-size:12px;opacity:.92}
  .card{background:var(--card);border:1px solid var(--border);border-radius:14px;padding:18px 20px}
  .wait-row{display:flex;justify-content:space-between;align-items:center;margin-bottom:14px}
  .lbl{font-size:11px;font-weight:700;letter-spacing:.06em;color:var(--muted);text-transform:uppercase}
  .wait-val{font-size:40px;font-weight:800;margin-top:4px}
  .badge{padding:7px 14px;border-radius:999px;font-size:12px;font-weight:800;letter-spacing:.05em;color:#fff}
  .FAST{background:var(--green)} .MODERATE{background:var(--amber)} .BUSY{background:var(--red)}
  .grid{display:grid;grid-template-columns:1fr 1fr;gap:10px}
  .stat{background:#0f172a;border:1px solid var(--border);border-radius:10px;padding:12px 14px}
  .stat-val{font-size:22px;font-weight:800;margin-top:4px;color:var(--cyan)}
  .controls{display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px;margin-top:10px}
  button{border:none;border-radius:10px;padding:11px 10px;font-weight:700;font-size:13px;color:#fff;cursor:pointer;transition:opacity .15s}
  button:hover{opacity:.9}
  .btn-in{background:var(--blue)} .btn-out{background:var(--green)} .btn-rst{background:#64748b}
  .foot{text-align:center;font-size:11px;color:var(--muted)}
</style>
</head>
<body>
<div class="wrap">
  <div class="hero">
    <div class="hero-kicker">KLH DEEMED TO BE UNIVERSITY • BATCH 08 • SEC 14</div>
    <h1>QueueSense</h1>
    <p>Know Your Wait Before You Stand • Live Counter Monitor</p>
  </div>
  <div class="card">
    <div class="wait-row">
      <div>
        <div class="lbl">Estimated Wait Time</div>
        <div class="wait-val" id="wait">0 mins</div>
      </div>
      <div class="badge FAST" id="badge">FAST</div>
    </div>
    <div class="grid">
      <div class="stat"><div class="lbl">Shoppers in Line</div><div class="stat-val" id="count" style="color:#fff">0</div></div>
      <div class="stat"><div class="lbl">Avg Billing Speed</div><div class="stat-val" id="avg">2.0 min</div></div>
      <div class="stat"><div class="lbl">Billing Desk</div><div class="stat-val" id="desk">FREE</div></div>
      <div class="stat"><div class="lbl">Total Served</div><div class="stat-val" id="served">0</div></div>
    </div>
  </div>
  <div class="card">
    <div class="lbl">Review Demo / Calibration Controls</div>
    <div class="controls">
      <button class="btn-in" onclick="act('/api/entry')">+1 Shopper Entry</button>
      <button class="btn-out" onclick="act('/api/exit')">-1 Shopper Exit</button>
      <button class="btn-rst" onclick="act('/api/reset')">Reset</button>
    </div>
  </div>
  <div class="foot">Formula: Wait = Queue Count × Avg Billing Time • Auto-updates every 1s</div>
</div>
<script>
async function refresh(){
  try{
    const r = await fetch('/api/status');
    const d = await r.json();
    document.getElementById('wait').textContent = Math.round(d.estimated_wait_min) + ' mins';
    document.getElementById('count').textContent = d.queue_count;
    document.getElementById('avg').textContent = d.avg_billing_min.toFixed(1) + ' min';
    document.getElementById('desk').textContent = d.desk_busy ? 'BUSY' : 'FREE';
    document.getElementById('served').textContent = d.total_served;
    const b = document.getElementById('badge');
    b.textContent = d.status_band;
    b.className = 'badge ' + d.status_band;
  }catch(e){}
}
async function act(url){
  await fetch(url,{method:'POST'});
  refresh();
}
refresh();
setInterval(refresh, 1000);
</script>
</body>
</html>
)rawliteral";

String buildStatusJson() {
  String json = "{";
  json += "\"lane_id\":\"" + String(LANE_ID) + "\",";
  json += "\"lane_label\":\"" + String(LANE_LABEL) + "\",";
  json += "\"queue_count\":" + String(state.queueCount) + ",";
  json += "\"avg_billing_min\":" + String(state.avgBillingMin, 2) + ",";
  json += "\"estimated_wait_min\":" + String(state.estimatedWaitMin, 2) + ",";
  json += "\"status_band\":\"" + getStatusBand() + "\",";
  json += "\"desk_busy\":" + String(state.deskBusy ? "true" : "false") + ",";
  json += "\"desk_distance_cm\":" + String(state.lastDistanceCm, 1) + ",";
  json += "\"total_served\":" + String(state.totalServed) + ",";
  json += "\"uptime_sec\":" + String(millis() / 1000UL) + ",";
  json += "\"last_event\":\"" + state.lastEvent + "\"";
  json += "}";
  return json;
}

void emitUsbTelemetry() {
  Serial.print("QS_JSON:");
  Serial.println(buildStatusJson());
}

void resetQueueState(const char* source) {
  state.queueCount = 0;
  state.avgBillingMin = DEFAULT_AVG_BILL_MIN;
  state.totalServed = 0;
  state.deskBusy = false;
  state.lastEvent = String("Reset (") + source + ")";
  updateQueueEstimatesAndLEDs();
  renderOLED();
  emitUsbTelemetry();
}

void pollUsbSerialCommands() {
  if (!Serial.available()) return;
  String cmd = Serial.readStringUntil('\n');
  cmd.trim();
  cmd.toUpperCase();
  if (cmd == "ENTRY" || cmd == "+1") {
    recordShopperEntry("USB App");
    emitUsbTelemetry();
  } else if (cmd == "EXIT" || cmd == "-1") {
    recordShopperExit("USB App");
    emitUsbTelemetry();
  } else if (cmd == "RESET") {
    resetQueueState("USB App");
  } else if (cmd == "STATUS") {
    emitUsbTelemetry();
  } else if (cmd == "PING") {
    Serial.printf("QS_PONG:{\"device\":\"QueueSense-ESP32\",\"firmware\":\"1.1.0\",\"lane_id\":\"%s\"}\n", LANE_ID);
  } else if (cmd.startsWith("SET_AVG:")) {
    float val = cmd.substring(8).toFloat();
    if (val >= 0.3f && val <= 15.0f) {
      state.avgBillingMin = val;
      state.lastEvent = String("Calibrated Avg: ") + String(val, 2) + "m";
      updateQueueEstimatesAndLEDs();
      renderOLED();
      emitUsbTelemetry();
    }
  }
}

void pushTelemetryToHub() {
  if (!HUB_SYNC_ENABLED || WiFi.status() != WL_CONNECTED) return;
  HTTPClient http;
  http.begin(HUB_TELEMETRY_URL);
  http.addHeader("Content-Type", "application/json");
  http.POST(buildStatusJson());
  http.end();
}

void setupWebServer() {
  server.on("/", HTTP_GET, []() {
    server.send_P(200, "text/html", DASHBOARD_HTML);
  });
  server.on("/api/status", HTTP_GET, []() {
    server.send(200, "application/json", buildStatusJson());
  });
  server.on("/api/entry", HTTP_POST, []() {
    recordShopperEntry("Web UI");
    emitUsbTelemetry();
    server.send(200, "application/json", buildStatusJson());
  });
  server.on("/api/exit", HTTP_POST, []() {
    recordShopperExit("Web UI");
    emitUsbTelemetry();
    server.send(200, "application/json", buildStatusJson());
  });
  server.on("/api/reset", HTTP_POST, []() {
    resetQueueState("Web UI");
    server.send(200, "application/json", buildStatusJson());
  });
  server.begin();
}

// ============================================================================
// 8. ARDUINO LIFECYCLE
// ============================================================================
void setup() {
  Serial.begin(115200);
  delay(200);
  Serial.println("\n=== QueueSense Booting (KLH Batch 08) ===");

  pinMode(PIN_IR_ENTRY, INPUT_PULLUP);
  pinMode(PIN_IR_EXIT, INPUT_PULLUP);
  pinMode(PIN_US_TRIG, OUTPUT);
  pinMode(PIN_US_ECHO, INPUT);
  pinMode(PIN_LED_RED, OUTPUT);
  pinMode(PIN_LED_YELLOW, OUTPUT);

  state.oledPresent = oledInit();
  if (state.oledPresent) {
    Serial.println("[DISPLAY] 0.96\" SSD1306 OLED detected at 0x3C");
  } else {
    Serial.println("[DISPLAY] OLED not detected on 0x3C — continuing in headless/Web mode");
  }

  if (HUB_SYNC_ENABLED) {
    WiFi.mode(WIFI_AP_STA);
    WiFi.begin(STA_SSID, STA_PASS);
  } else {
    WiFi.mode(WIFI_AP);
  }
  WiFi.softAP(AP_SSID, AP_PASS);
  Serial.print("[WIFI] SoftAP '");
  Serial.print(AP_SSID);
  Serial.print("' ready at http://");
  Serial.println(WiFi.softAPIP());

  setupWebServer();
  updateQueueEstimatesAndLEDs();
  renderOLED();
}

void loop() {
  unsigned long now = millis();
  server.handleClient();
  pollUsbSerialCommands();
  pollIRGates(now);

  if (now - lastUsPollMs >= US_POLL_INTERVAL_MS) {
    lastUsPollMs = now;
    pollUltrasonicTimer(now);
  }

  if (now - lastOledDrawMs >= 1000UL) {
    lastOledDrawMs = now;
    renderOLED();
    emitUsbTelemetry();
  }

  if (HUB_SYNC_ENABLED && (now - lastHubPushMs >= 2000UL)) {
    lastHubPushMs = now;
    pushTelemetryToHub();
  }
}
