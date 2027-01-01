# QueueSense Windows Releases

Download the latest standalone Windows desktop app (**`QueueSense.exe`**) from the **[GitHub Releases](../../releases)** page—or build it locally from source in one command.

## What `QueueSense.exe` Does Out of the Box

1. **USB Plug-and-Play Auto-Detection:** Plug your QueueSense ESP32 into any Windows PC via USB—the app scans COM ports every 2 seconds, auto-connects at `115200` baud, and displays the live **0.96" OLED Hardware Digital Twin**, **Traffic-Light LEDs**, **HC-SR04 Ultrasonic Radar**, and **Serial Telemetry Monitor**.
2. **Direct Hardware Control:** Trigger `+1 Entry`, `-1 Exit`, `Calibrate Avg Speed`, and `Reset` directly over USB.
3. **Virtual USB ESP32 Mode:** Test the entire hardware + hub workflow even without a physical board plugged in.
4. **Full Project Suite Inside One App:** Includes the Multi-Lane Store Command Center, Customer Signage Kiosk, Business ROI Studio, Hardware Pinout Schematic, Execution Videos, and ESP32 Firmware viewer.

## Build Locally on Windows

```powershell
.\releases\build_windows.ps1
```

Outputs `releases\QueueSense.exe`.
