# QueueSense Releases — Windows & macOS Downloads

Every QueueSense release on the **[GitHub Releases](https://github.com/HarshithVarma-28/QueueSense/releases)** page includes dedicated, clearly labeled installers and bundles for **both Windows and macOS**, plus the **ESP32 Firmware Kit** and **Python Package**.

## Which File Should I Download?

| OS / Platform | File Name | Best For |
|---|---|---|
| 🪟 **Windows 10 / 11 (x64)** | `QueueSense-Windows-x64-Installer.exe` | Standard PC installation (Start Menu, Desktop icon, Uninstaller) |
| 🪟 **Windows 10 / 11 (Portable)** | `QueueSense-Windows-x64-Portable.exe` | Single-file portable run (includes 1-click *"Install to PC"* inside app) |
| 🪟 **Windows Portable ZIP** | `QueueSense-Windows-x64-Portable.zip` | Zipped portable `.exe` + README + License |
| 🍎 **macOS (Apple Silicon M1–M4)** | `QueueSense-macOS-AppleSilicon.dmg` | Standard Mac drag-to-`Applications` disk image |
| 🍎 **macOS App Archive** | `QueueSense-macOS-AppleSilicon.zip` | Zipped `QueueSense Studio.app` |
| 🔌 **ESP32 Hardware** | `QueueSense-ESP32-Firmware-Kit.zip` | Flashing `QueueSense.ino` + wiring schematic + Wokwi sim |
| 🐍 **Python Package** | `queuesense_hub-*.whl` | `pip install` (`queuesense-hub` / `queuesense-desktop` CLI) |

## Build Windows Installer / Portable Locally

```powershell
.\releases\build_windows.ps1
```
