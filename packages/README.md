# QueueSense Distributable Packages

QueueSense ships complete packages for every platform across **GitHub Packages** and **GitHub Releases**:

| Package | Where Stored | Install / Run Command |
|---|---|---|
| 🐳 **Docker Multi-Arch Container** (`linux/amd64`, `linux/arm64`) | **GitHub Packages (GHCR)** | `docker pull ghcr.io/harshithvarma-28/queuesense-hub:latest` |
| 🪟 **Windows Installer & Portable** (`QueueSense-Windows-x64-Installer.exe`, `QueueSense-Windows-x64-Portable.exe`) | **GitHub Releases** | Download & run from [Releases](https://github.com/HarshithVarma-28/QueueSense/releases) |
| 🍎 **macOS Disk Image & App** (`QueueSense-macOS-AppleSilicon.dmg`, `QueueSense-macOS-AppleSilicon.zip`) | **GitHub Releases** | Drag `QueueSense Studio.app` to `Applications` |
| 🐍 **Python Package** (`queuesense_hub-*.whl`) | **GitHub Releases** & Git | `pip install "git+https://github.com/HarshithVarma-28/QueueSense.git"` |
| 🔌 **ESP32 Firmware & Wiring Kit** (`QueueSense-ESP32-Firmware-Kit.zip`) | **GitHub Releases** | Extract & flash `firmware/QueueSense/QueueSense.ino` |

## Build Python & Firmware Packages Locally

```powershell
.\packages\build_packages.ps1
```
