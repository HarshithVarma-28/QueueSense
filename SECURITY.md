# Security Policy

## Hardware & Network Scope

- **Default SoftAP Credentials:** The standalone ESP32 firmware defaults to `QueueSense-KLH-B08` / `queuesense` for classroom/lab prototyping. **Always change `AP_SSID`, `AP_PASS`, and store `STA_SSID`/`STA_PASS` before commercial deployment.**
- **No PII / Camera Capture:** QueueSense uses non-identifying infrared beam breaks and ultrasonic distance pulses—no video, images, or personal customer identifiers are collected or stored.
- **Electrical Safety:** Always maintain the `1 kΩ / 2 kΩ` voltage divider on the HC-SR04 `ECHO` line to prevent `5V` over-voltage stress on the ESP32 `3.3V` GPIO.

## Reporting a Vulnerability

Please open a private security advisory or contact the maintainers directly rather than posting exploitable details in public issues.
