"""Privacy-aware RSSI motion-sensing prototype for Windows.

This uses only the signal strength of the Wi-Fi interface connected to the AP.
It is intentionally not a packet sniffer and does not inspect network traffic.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import os
import re
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path


@dataclass
class WifiSample:
    timestamp: str
    ssid: str
    rssi: float
    channel: str


def read_wifi_sample(rssi_regex: str = r"^\s*Signal\s*:\s*(\d+)%") -> WifiSample:
    """Read connected-interface metadata using a built-in Windows command."""
    try:
        result = subprocess.run(
            ["netsh", "wlan", "show", "interfaces"],
            capture_output=True,
            text=True,
            timeout=8,
            check=False,
            encoding="utf-8",
            errors="replace",
        )
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError("Windows netsh could not be run") from exc

    text = result.stdout
    # netsh reports Signal as a percentage. Values are converted to dBm-like
    # units only for convenience; the detector uses changes, not absolute dBm.
    match = re.search(rssi_regex, text, re.MULTILINE | re.IGNORECASE)
    if not match:
        raise RuntimeError(
            "No connected Wi-Fi interface found (or netsh output is not English). "
            "Try: netsh wlan show interfaces"
        )
    percent = float(match.group(1))
    ssid_match = re.search(r"^\s*SSID\s*:\s*(.+?)\s*$", text, re.MULTILINE)
    channel_match = re.search(r"^\s*Channel\s*:\s*(.+?)\s*$", text, re.MULTILINE)
    return WifiSample(
        timestamp=dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        ssid=ssid_match.group(1).strip() if ssid_match else "unknown",
        rssi=percent,
        channel=channel_match.group(1).strip() if channel_match else "unknown",
    )


def run(args: argparse.Namespace) -> None:
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    exists = output.exists() and output.stat().st_size > 0
    with output.open("a", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=["timestamp", "ssid", "rssi_percent", "channel", "score", "state"]
        )
        if not exists:
            writer.writeheader()

        print(f"Calibrating for {args.calibration:.0f}s. Keep the room still...")
        values: list[float] = []
        deadline = time.monotonic() + args.calibration
        while time.monotonic() < deadline:
            sample = read_wifi_sample(args.rssi_regex)
            values.append(sample.rssi)
            print(f"  RSSI {sample.rssi:5.1f}%", end="\r", flush=True)
            time.sleep(args.interval)
        baseline = sum(values) / len(values)
        deviation = max(1.0, sum(abs(v - baseline) for v in values) / len(values))
        print(f"\nBaseline: {baseline:.1f}% | normal variation: {deviation:.1f}%")
        if len(set(values)) == 1:
            print("Warning: Windows reported the same RSSI value throughout calibration.")
            print("This Wi-Fi adapter/driver may not provide enough resolution for sensing.")
        print("Sensing started. Press Ctrl+C to stop.")

        score = 0.0
        confirmations = 0
        while True:
            sample = read_wifi_sample(args.rssi_regex)
            # Adapt slowly so gradual environmental changes do not become alerts.
            score = abs(sample.rssi - baseline) / deviation
            state = "MOTION" if score >= args.threshold else "quiet"
            if state == "MOTION":
                confirmations += 1
            else:
                confirmations = 0
            alert = confirmations >= args.confirmations
            if alert:
                state = "MOTION CONFIRMED"
            writer.writerow({"timestamp": sample.timestamp, "ssid": sample.ssid,
                             "rssi_percent": f"{sample.rssi:.1f}", "channel": sample.channel,
                             "score": f"{score:.2f}", "state": state})
            stream.flush()
            print(f"{sample.timestamp}  RSSI {sample.rssi:5.1f}%  score {score:4.2f}  {state}")
            if state == "quiet":
                baseline = 0.98 * baseline + 0.02 * sample.rssi
            time.sleep(args.interval)


def main() -> None:
    parser = argparse.ArgumentParser(description="Local RSSI motion sensing prototype")
    parser.add_argument("--interval", type=float, default=2.0, help="seconds between samples")
    parser.add_argument("--calibration", type=float, default=30.0, help="calibration seconds")
    parser.add_argument("--threshold", type=float, default=3.0, help="change score for motion")
    parser.add_argument("--confirmations", type=int, default=2, help="consecutive samples required")
    parser.add_argument("--output", default=os.path.join("data", "measurements.csv"))
    parser.add_argument("--rssi-regex", default=r"^\s*Signal\s*:\s*(\d+)%")
    args = parser.parse_args()
    if args.interval <= 0 or args.calibration <= 0 or args.confirmations < 1:
        parser.error("interval/calibration must be positive and confirmations at least 1")
    try:
        run(args)
    except KeyboardInterrupt:
        print("\nStopped.")
    except RuntimeError as exc:
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
