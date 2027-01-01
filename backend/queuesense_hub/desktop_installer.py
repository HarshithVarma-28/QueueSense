"""Native PC installation, Start Menu / Desktop shortcut, and uninstaller helper."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

APP_NAME = "QueueSense Studio"
APP_VERSION = "1.4.0"
EXE_NAME = "QueueSense.exe"


def _windows_install_dir() -> Path:
    return Path(os.getenv("LOCALAPPDATA", Path.home())) / "Programs" / "QueueSense"


def _windows_desktop_dir() -> Path:
    # Handle OneDrive-redirected Desktop cleanly via Shell Folders or fallback
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders",
        ) as key:
            val, _ = winreg.QueryValueEx(key, "Desktop")
            return Path(os.path.expandvars(val))
    except Exception:
        return Path.home() / "Desktop"


def _windows_start_menu_dir() -> Path:
    return Path(os.getenv("APPDATA", Path.home())) / "Microsoft" / "Windows" / "Start Menu" / "Programs"


def _find_source_exe(resource_root: Path) -> Path | None:
    if getattr(sys, "frozen", False):
        exe = Path(sys.executable)
        return exe if exe.exists() else None
    for name in ("QueueSense-Windows-x64-Portable.exe", EXE_NAME):
        candidate = resource_root / "releases" / name
        if candidate.exists():
            return candidate
    return None


def get_install_status(resource_root: Path) -> dict[str, Any]:
    """Return installation status on the current OS."""
    if sys.platform == "win32":
        install_dir = _windows_install_dir()
        installed_exe = install_dir / EXE_NAME
        desktop_lnk = _windows_desktop_dir() / f"{APP_NAME}.lnk"
        start_lnk = _windows_start_menu_dir() / f"{APP_NAME}.lnk"
        return {
            "platform": "windows",
            "is_frozen": bool(getattr(sys, "frozen", False)),
            "can_install": _find_source_exe(resource_root) is not None,
            "is_installed": installed_exe.exists(),
            "install_dir": str(install_dir),
            "installed_exe": str(installed_exe),
            "desktop_shortcut": desktop_lnk.exists(),
            "start_menu_shortcut": start_lnk.exists(),
            "version": APP_VERSION,
        }
    if sys.platform == "darwin":
        apps_dir = Path.home() / "Applications" / "QueueSense Studio.app"
        return {
            "platform": "macos",
            "is_frozen": bool(getattr(sys, "frozen", False)),
            "can_install": bool(getattr(sys, "frozen", False)),
            "is_installed": apps_dir.exists() or Path("/Applications/QueueSense Studio.app").exists(),
            "install_dir": str(apps_dir),
            "desktop_shortcut": False,
            "start_menu_shortcut": False,
            "version": APP_VERSION,
        }
    return {
        "platform": sys.platform,
        "is_frozen": bool(getattr(sys, "frozen", False)),
        "can_install": False,
        "is_installed": False,
        "install_dir": "",
        "desktop_shortcut": False,
        "start_menu_shortcut": False,
        "version": APP_VERSION,
    }


def _create_windows_shortcut(shortcut_path: Path, target_exe: Path, working_dir: Path, icon_path: Path) -> None:
    shortcut_path.parent.mkdir(parents=True, exist_ok=True)
    ps_script = (
        "$ws = New-Object -ComObject WScript.Shell; "
        f"$sc = $ws.CreateShortcut('{str(shortcut_path).replace(chr(39), chr(39)*2)}'); "
        f"$sc.TargetPath = '{str(target_exe).replace(chr(39), chr(39)*2)}'; "
        f"$sc.WorkingDirectory = '{str(working_dir).replace(chr(39), chr(39)*2)}'; "
        f"$sc.IconLocation = '{str(icon_path).replace(chr(39), chr(39)*2)},0'; "
        "$sc.Description = 'QueueSense Studio — USB Hardware & Store Command Center'; "
        "$sc.Save()"
    )
    subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_script],
        check=True,
        capture_output=True,
    )


def _register_windows_uninstall(install_dir: Path, exe_path: Path, icon_path: Path) -> None:
    import winreg

    reg_path = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\QueueSense"
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, reg_path) as key:
        winreg.SetValueEx(key, "DisplayName", 0, winreg.REG_SZ, APP_NAME)
        winreg.SetValueEx(key, "DisplayVersion", 0, winreg.REG_SZ, APP_VERSION)
        winreg.SetValueEx(key, "Publisher", 0, winreg.REG_SZ, "QueueSense Project")
        winreg.SetValueEx(key, "InstallLocation", 0, winreg.REG_SZ, str(install_dir))
        winreg.SetValueEx(key, "DisplayIcon", 0, winreg.REG_SZ, str(icon_path))
        winreg.SetValueEx(
            key,
            "UninstallString",
            0,
            winreg.REG_SZ,
            f'"{exe_path}" --uninstall',
        )
        winreg.SetValueEx(key, "NoModify", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(key, "NoRepair", 0, winreg.REG_DWORD, 1)


def install_to_pc(resource_root: Path) -> dict[str, Any]:
    """Install QueueSense Studio into user Applications with Desktop & Start Menu shortcuts."""
    if sys.platform != "win32":
        return get_install_status(resource_root)

    src_exe = _find_source_exe(resource_root)
    if src_exe is None:
        raise FileNotFoundError("QueueSense.exe binary not found to install.")

    install_dir = _windows_install_dir()
    install_dir.mkdir(parents=True, exist_ok=True)
    target_exe = install_dir / EXE_NAME
    if src_exe.resolve() != target_exe.resolve():
        shutil.copy2(src_exe, target_exe)

    ico_src = resource_root / "desktop" / "queuesense.ico"
    ico_dst = install_dir / "queuesense.ico"
    if ico_src.exists() and ico_src.resolve() != ico_dst.resolve():
        shutil.copy2(ico_src, ico_dst)
    icon_target = ico_dst if ico_dst.exists() else target_exe

    _create_windows_shortcut(_windows_desktop_dir() / f"{APP_NAME}.lnk", target_exe, install_dir, icon_target)
    _create_windows_shortcut(_windows_start_menu_dir() / f"{APP_NAME}.lnk", target_exe, install_dir, icon_target)
    _register_windows_uninstall(install_dir, target_exe, icon_target)
    return get_install_status(resource_root)


def uninstall_from_pc(resource_root: Path) -> dict[str, Any]:
    """Remove QueueSense Studio shortcuts, registry registration, and local binary."""
    if sys.platform != "win32":
        return get_install_status(resource_root)

    for lnk in (
        _windows_desktop_dir() / f"{APP_NAME}.lnk",
        _windows_start_menu_dir() / f"{APP_NAME}.lnk",
    ):
        if lnk.exists():
            lnk.unlink(missing_ok=True)

    try:
        import winreg

        winreg.DeleteKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Uninstall\QueueSense",
        )
    except OSError:
        pass

    install_dir = _windows_install_dir()
    target_exe = install_dir / EXE_NAME
    # If not currently executing the installed copy itself, remove directory immediately
    if not (getattr(sys, "frozen", False) and Path(sys.executable).resolve() == target_exe.resolve()):
        shutil.rmtree(install_dir, ignore_errors=True)
    return get_install_status(resource_root)
