<p align="center">
  <img src="assets/logo.jpg" alt="Windows Driver Updater Logo" width="180" style="border-radius: 28px; box-shadow: 0 8px 24px rgba(0,0,0,0.5);"/>
</p>

<h1 align="center">Windows Driver Updater</h1>

<p align="center">
  <b>A Lightweight, Fast, and Open-Source Driver Management Suite for Windows 10 & 11</b><br>
  Scans hardware devices, queries Microsoft Update Catalog for WHQL-certified drivers, creates automatic backups, and installs updates safely.
</p>

<p align="center">
  <a href="https://github.com/AbdulMoizAns/win-driver-updater/releases"><img src="https://img.shields.io/github/v/release/AbdulMoizAns/win-driver-updater?include_prereleases&color=blue" alt="Release"/></a>
  <img src="https://img.shields.io/badge/Platform-Windows%2010%20%7C%2011-0078D4?logo=windows&logoColor=white" alt="Platform"/>
  <img src="https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12-3776AB?logo=python&logoColor=white" alt="Python"/>
  <img src="https://img.shields.io/badge/Driver%20Integrity-100%25%20WHQL%20Signed-success" alt="WHQL"/>
  <img src="https://img.shields.io/badge/Architecture-x64%20%7C%20x86%20%7C%20ARM64-lightgrey" alt="Architecture"/>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-purple.svg" alt="License"/></a>
</p>

---

## 📌 Table of Contents
- [Why Windows Driver Updater?](#-why-windows-driver-updater)
- [Key Features](#-key-features)
- [How It Works (Architecture)](#-how-it-works-architecture)
- [Installation & Quickstart](#-installation--quickstart)
- [Compiling Standalone EXE](#-compiling-standalone-exe)
- [CLI Command Reference](#-cli-command-reference)
- [Safety & Rollback Protection](#-safety--rollback-protection)
- [Frequently Asked Questions (FAQ)](#-frequently-asked-questions-faq)
- [Contributing](#-contributing)
- [License](#-license)

---

## 💡 Why Windows Driver Updater?

Most commercial driver updaters (e.g., Driver Booster, Driver Easy) are bloated, ad-supported, require paid subscriptions, and often bundle untested drivers from obscure sources that can trigger the dreaded **Blue Screen of Death (BSOD)**.

**Windows Driver Updater** is built with a different philosophy:
1. **100% Open-Source & Transparent**: Every line of Python code is inspectable. No telemetry, no background ads, no paywalls.
2. **Strict WHQL Signature Enforcement**: Sources official `.cab` packages directly from the **Microsoft Update Catalog** (`catalog.update.microsoft.com`) and **Windows Update Agent (WUA)**.
3. **Native Windows Integration**: Utilizes Windows native tools (`pnputil.exe`, `CIM/WMI`, `expand.exe`) without requiring bloated third-party background services.
4. **Safety First**: Full driver export, system restore points, rollback checkpoints, and pre-update health checks.

---

## 🚀 Key Features

| Feature | Description |
| :--- | :--- |
| 🔍 **Hardware & Driver Scanner** | Enumerates all physical and virtual devices, extracts exact **Hardware IDs** (`PCI\VEN_xxxx&DEV_xxxx`, `USB\VID_xxxx&PID_xxxx`), driver versions, release dates, and flags problem devices (Code 28 missing drivers, Code 10 failures). |
| 🌐 **Microsoft Update Catalog Query** | Connects directly to Microsoft's cloud catalog via HTTPS to retrieve authentic OEM drivers (Intel, Realtek, NVIDIA, AMD, Lenovo, Dell, HP). |
| 🏥 **System Health Check** | Analyzes disk space, restore point status, and pending Windows reboots before modifying any drivers. |
| 📊 **HTML & JSON Report Generation** | Generates beautiful, styled HTML audit reports of all hardware and opens them in your default browser with one click. |
| 🔄 **Granular Rollback Manager** | Checkpoint system that saves previous driver states and allows rolling back individual devices to their exact prior version. |
| ⏰ **Automated Task Scheduler** | Direct integration with Windows Task Scheduler (`schtasks.exe`) to run daily or weekly scans in the background. |
| 🚫 **Driver Exclusion / Ignore List** | Easily exclude sensitive or customized drivers from updates with persistent configuration. |
| ⬇️ **Real-Time Download Tracking** | Displays live download speeds, percentage (0-100%), and megabytes transferred (`18.4 MB / 42.0 MB`). |
| 🎨 **High-DPI Razor-Sharp Dark GUI** | Supports Windows Per-Monitor V2 High-DPI scaling (125%, 150%, 200%) with custom taskbar icon integration. |
| 💻 **Automated CLI Mode** | Run audits, health checks, backups, and online update checks directly from PowerShell or Command Prompt. |

---

## 🏗️ How It Works (Architecture)

```
+-------------------------------------------------------------------------------+
|                           Windows Driver Updater                             |
+-------------------------------------------------------------------------------+
                                        |
     +----------------------------------+----------------------------------+
     |                                  |                                  |
     v                                  v                                  v
[ Desktop GUI ]                 [ CLI Engine ]                 [ Auto-UAC Batch ]
(ui/app_gui.py)                   (main.py)                        (run.bat)
     |                                  |                                  |
     +----------------------------------+----------------------------------+
                                        |
     +----------------------------------+----------------------------------+
     |                                  |                                  |
     v                                  v                                  v
[ Device Scanner ]              [ Driver Fetcher ]            [ Safety & Reports ]
 (core/scanner.py)              (core/fetcher.py)              (core/safety.py)
     |                                  |                                  |
     +---> pnputil.exe                  +---> MS Update Catalog            +---> Health Check
     +---> CIM/WMI Win32_PnPEntity      +---> WUA COM API                  +---> Rollback Points
     +---> Hardware IDs & Versions      +---> WHQL Signed CABs             +---> HTML Reports
```

---

## 💻 Installation & Quickstart

### Prerequisites
- **Operating System**: Windows 10 or Windows 11 (64-bit / 32-bit)
- **Python**: Version 3.10 or higher
- **Administrator Rights**: Required for driver installation and full hardware export.

### 1. Clone the Repository
```powershell
git clone https://github.com/AbdulMoizAns/win-driver-updater.git
cd win-driver-updater
```

### 2. Run the Application
Simply double-click **`run.bat`** (it will auto-detect Python and elevate Administrator privileges).

Alternatively, run directly from terminal:
```powershell
# Run GUI
python main.py

# Or with py launcher
py -3 main.py
```

---

## 📦 Compiling Standalone EXE

You can generate a standalone portable `.exe` that runs on **any Windows PC without needing Python installed**:

1. Double-click **`build_exe.bat`**.
2. PyInstaller will automatically compile all code, assets, and icons into a single executable:
   ```
   dist\WindowsDriverUpdater.exe
   ```
3. Copy `WindowsDriverUpdater.exe` to a USB drive or distribute it anywhere!

---

## ⌨️ CLI Command Reference

The application can also be run entirely from the command line without opening the GUI:

```powershell
# Full Hardware & Driver Scan
python main.py --scan

# Run Pre-Installation Health Check
python main.py --health-check

# Check Online Driver Updates for Network & Display
python main.py --check-updates

# Export All Drivers to Backup Folder
python main.py --backup "C:\MyDriverBackups"

# Generate Scan Report (HTML or JSON)
python main.py --report html

# List Available Rollback Points
python main.py --list-rollbacks

# Schedule Daily Background Scan at 09:00 AM
python main.py --schedule-daily 09:00

# List Scheduled Tasks
python main.py --list-tasks
```

---

## 🛡️ Safety & Rollback Protection

Modifying drivers carries inherent risks if done improperly. This project incorporates multiple layers of safety:

1. **WHQL Signature Verification**: Only drivers with genuine digital signatures from Microsoft Windows Hardware Compatibility Publisher are installed.
2. **Pre-Update Health Check**: Verifies free disk space and checks if a reboot is pending before altering system files.
3. **Rollback Checkpoints**: Creates dedicated rollback checkpoints with metadata before modifying any device.
4. **Driver Store Isolation**: Installs drivers via `pnputil.exe`, ensuring Windows stages and verifies driver catalog hashes before loading them into kernel mode.
5. **Windows Restore Point**: Integrates with PowerShell `Checkpoint-Computer` to create a `DEVICE_DRIVER_INSTALL` restore point before updating.

---

## ❓ Frequently Asked Questions (FAQ)

#### Q: Why does this app require Administrator permissions?
> **A**: Windows restricts driver installation and kernel device configuration to Administrator accounts to prevent malware from modifying low-level hardware drivers.

#### Q: Can this app cause a Blue Screen (BSOD)?
> **A**: No, because unlike commercial driver tools that distribute repackaged or custom modified drivers, this tool exclusively fetches official, digitally signed WHQL packages from Microsoft's official CDN (`download.windowsupdate.com`).

#### Q: What is a Code 28 error?
> **A**: Code 28 in Windows Device Manager means the driver for that piece of hardware is missing. The app's scanner specifically detects these devices and displays their exact Vendor and Device IDs so matching drivers can be fetched.

#### Q: How do I exclude a driver from updating?
> **A**: In the GUI, simply right-click any device in the list and select **"🚫 Toggle Ignore / Exclude"** (or double-click to view device properties and click Ignore).

---

## 🤝 Contributing

Contributions are welcome! If you'd like to improve the scanner, enhance the GUI, or add additional open-source driver pack sources:
1. Fork the Project.
2. Create your Feature Branch (`git checkout -b feature/AmazingFeature`).
3. Commit your Changes (`git commit -m 'Add some AmazingFeature'`).
4. Push to the Branch (`git push origin feature/AmazingFeature`).
5. Open a Pull Request.

---

## 📄 License

Distributed under the **MIT License**. See [LICENSE](LICENSE) for more information.

---

<p align="center">
  Developed with ❤️ by <a href="https://github.com/AbdulMoizAns"><b>Abdul Moiz Ansari</b></a>
</p>

---

## ⚡ More Open-Source Tools by [Abdul Moiz Ansari](https://github.com/AbdulMoizAns)

| Project | What It Does | Stack |
| :--- | :--- | :--- |
| [**Windows Driver Updater**](https://github.com/AbdulMoizAns/win-driver-updater) | WHQL-certified Windows 10/11 driver updater & hardware scanner with rollback | `Python` `Win32` `pnputil` |
| [**Adox Ad Blocker**](https://github.com/AbdulMoizAns/adox) | Privacy-friendly Manifest V3 Chrome/Edge ad & tracker blocker (no telemetry) | `JavaScript` `MV3` `DNR` |
| [**XION VPN Workstation**](https://github.com/AbdulMoizAns/XION-VPN) | Autonomous Windows desktop VPN with Sing-Box Layer-3 TUN & Cloudflare DoH | `Python` `Sing-Box` `Wintun` |
| [**SHOX System Guardian**](https://github.com/AbdulMoizAns/shox) | Zero-dependency Windows monitor, RAM cleaner, hang watchdog & taskbar mini-bar | `Python` `Win32 API` |
| [**Drox Screen Studio**](https://github.com/AbdulMoizAns/drox) | GPU-accelerated screen annotation, whiteboard & synchronized FFmpeg recorder | `Python` `PyQt6` `FFmpeg` |
| [**ALPHA Typing Assistant**](https://github.com/AbdulMoizAns/typing-assistant) | Offline AI system-wide next-word predictor & autocomplete for Windows | `Python` `NLP` `pynput` |

🌐 **Portfolio:** [abdulmoizans.netlify.app](https://abdulmoizans.netlify.app/) · 💼 **LinkedIn:** [abdul-moiz-ansari](https://www.linkedin.com/in/abdul-moiz-ansari-91a132234)
