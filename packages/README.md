# QueueSense Distributable Packages

QueueSense ships as four complete, ready-to-use packages hosted on GitHub (**GitHub Packages** + **GitHub Releases**):

| Package | Where Stored | Install / Run Command |
|---|---|---|
| **Docker Multi-Arch Container** (`linux/amd64`, `linux/arm64`) | **GitHub Packages (GHCR)** | `docker pull ghcr.io/harshithvarma-28/queuesense-hub:latest` |
| **Windows Desktop App & Installer** (`QueueSense-Setup-x64.exe`, `QueueSense.exe`) | **GitHub Releases** | Download & run (`v1.3.1+`) |
| **macOS Desktop App** (`QueueSense-macOS.zip`) | **GitHub Releases** | Unzip & open `QueueSense Studio.app` |
| **Python Package** (`queuesense_hub-*.whl`) | **GitHub Releases** & Git | `pip install "git+https://github.com/HarshithVarma-28/QueueSense.git"` |
| **ESP32 Firmware & Wiring Kit** (`QueueSense-Firmware.zip`) | **GitHub Releases** | Extract & flash `QueueSense/QueueSense.ino` |

## Build Python & Firmware Packages Locally

```powershell
.\packages\build_packages.ps1
```
