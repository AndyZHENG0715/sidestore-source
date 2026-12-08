"""Map Info.plist privacy keys to SideStore / AltStore permission fields."""

from __future__ import annotations

# SideStore classic permission types (sidestore-source-types PermissionType).
SIDESTORE_PRIVACY_MAP: dict[str, str] = {
    "NSPhotoLibraryUsageDescription": "photos",
    "NSPhotoLibraryAddUsageDescription": "photos",
    "NSCameraUsageDescription": "camera",
    "NSLocationWhenInUseUsageDescription": "location",
    "NSLocationAlwaysAndWhenInUseUsageDescription": "location",
    "NSLocationAlwaysUsageDescription": "location",
    "NSLocationUsageDescription": "location",
    "NSContactsUsageDescription": "contacts",
    "NSRemindersUsageDescription": "reminders",
    "NSRemindersFullAccessUsageDescription": "reminders",
    "NSAppleMusicUsageDescription": "music",
    "NSMicrophoneUsageDescription": "microphone",
    "NSSpeechRecognitionUsageDescription": "speech-recognition",
    "NSBluetoothAlwaysUsageDescription": "bluetooth",
    "NSBluetoothPeripheralUsageDescription": "bluetooth",
    "NSBluetoothWhileInUseUsageDescription": "bluetooth",
    "NSLocalNetworkUsageDescription": "network",
    "NSCalendarsUsageDescription": "calendars",
    "NSCalendarsFullAccessUsageDescription": "calendars",
    "NSCalendarsWriteOnlyAccessUsageDescription": "calendars",
    "NSFaceIDUsageDescription": "faceid",
    "NSSiriUsageDescription": "siri",
    "NSMotionUsageDescription": "motion",
}


def sidestore_permissions(info: dict) -> list[dict[str, str]]:
    seen: set[str] = set()
    out: list[dict[str, str]] = []
    for key, ptype in SIDESTORE_PRIVACY_MAP.items():
        if key not in info or ptype in seen:
            continue
        usage = info[key]
        if not isinstance(usage, str) or not usage.strip():
            continue
        seen.add(ptype)
        out.append({"type": ptype, "usageDescription": usage.strip()})

    modes = info.get("UIBackgroundModes") or []
    if isinstance(modes, list):
        if "audio" in modes and "background-audio" not in seen:
            out.append(
                {
                    "type": "background-audio",
                    "usageDescription": "App declares the audio background mode.",
                }
            )
            seen.add("background-audio")
        if "fetch" in modes and "background-fetch" not in seen:
            out.append(
                {
                    "type": "background-fetch",
                    "usageDescription": "App declares the fetch background mode.",
                }
            )
    return out


def altstore_privacy(info: dict) -> dict[str, str]:
    privacy: dict[str, str] = {}
    for key, value in info.items():
        if not key.endswith("UsageDescription"):
            continue
        if isinstance(value, str) and value.strip():
            privacy[key] = value.strip()
    return privacy
