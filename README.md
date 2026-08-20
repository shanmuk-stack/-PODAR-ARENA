# Wi-Fi Sensing Starter for Archer C20

A small, privacy-aware starter project for experimenting with **motion/occupancy detection from Wi-Fi signal changes** on a Windows laptop.

## Is this possible with your equipment?

**Yes, as a proof of concept.** Your Dell (4th-generation i5, 8 GB RAM, SSD, 64-bit Windows) is more than capable of collecting a signal measurement every few seconds and running the detector locally.

There is an important limitation: the TP-Link Archer C20 is a normal consumer access point. Its stock firmware does not normally expose channel state information (CSI), and this project does not attempt to bypass or modify the router. Therefore the starter uses the laptop's connected Wi-Fi **RSSI** (received signal strength) as a coarse motion indicator. It can detect a change near the Wi-Fi path, but it cannot identify a person, see through walls reliably, or replace a camera/alarm system.

For research-grade Wi-Fi sensing, use supported CSI hardware/software such as an ESP32 CSI node or a Linux-compatible Wi-Fi adapter and CSI tool. The Archer C20 may still provide the Wi-Fi link, but it is not the CSI sensor.

Only monitor a home/network where you have permission. Do not use this to monitor people without their informed consent.

## Quick start on Windows

1. Connect the Dell to the Archer C20 Wi-Fi. Keep the laptop in a fixed position.
2. Install Python 3.10+ from [python.org](https://www.python.org/downloads/windows/). In the installer, enable **Add python.exe to PATH**, then finish the installation.
   Alternatively, in PowerShell you can install it with `winget install Python.Python.3.12`.
3. Close and reopen PowerShell, then verify the installation:

```powershell
python --version
```

If `python` still opens the Microsoft Store message, use the Python launcher instead:

```powershell
py --version
```

You can also disable the Store aliases in **Settings > Apps > Advanced app settings > App execution aliases** by turning off `python.exe` and `python3.exe`.

4. Change directory to the folder containing `wifi_sensing.py`. For example:

```powershell
cd "$HOME\Downloads\wifi-sensing"
```

Use the actual folder where you saved the project. Confirm it is the right folder with:

```powershell
Get-ChildItem wifi_sensing.py
```

5. Run:

```powershell
python wifi_sensing.py --calibration 30 --interval 2
```

Stand still and keep the room empty during calibration. After calibration, the program prints the RSSI, a change score, and a motion/quiet state. Press `Ctrl+C` to stop. Measurements are saved locally to `data/measurements.csv`. This is a data file, not a command: to view it in PowerShell use:

```powershell
Get-Content .\data\measurements.csv
```

or open it in Notepad:

```powershell
notepad .\data\measurements.csv
```

For a more sensitive detector:

```powershell
python wifi_sensing.py --calibration 45 --interval 1 --threshold 3.0 --confirmations 3
```

The default is intentionally conservative. Run several tests with and without movement before choosing a threshold.

## What the program does

- Reads the currently connected Wi-Fi signal using Windows `netsh wlan show interfaces`.
- Calibrates a rolling baseline for RSSI.
- Smooths short-term noise and raises a local alert only after several consecutive changes.
- Writes timestamp, RSSI, SSID, channel and score to a CSV file.
- Does not capture packets, passwords, audio, video, or content from other users.

## Troubleshooting

- If it says `No connected Wi-Fi interface found`, connect to the Archer C20 and run `netsh wlan show interfaces` manually. If your Windows output is not English, pass `--rssi-regex` with a suitable regular expression or use the simulator to test the rest of the project.
- RSSI may stay nearly constant on some adapters. That is a hardware/driver limitation, not a Python problem.
- The laptop must remain still; moving it changes the signal more than a room occupant might.
- A microwave, another access point, doors, walls, and changing clients can create false alarms.

## Safe development plan

1. **Baseline:** test this RSSI prototype in one room and measure false alarms for a full day.
2. **Improve sensing:** add a second fixed receiver or an ESP32 CSI node; compare several signal features instead of one RSSI number.
3. **Alerts:** only after validation, add a local notification (for example, a sound or a desktop notification). Keep the CSV local and rotate it.
4. **Security:** use WPA2/WPA3, a strong router password, updated firmware, and do not expose a dashboard directly to the internet.

This is an educational detector, not a safety-critical surveillance or security system.
