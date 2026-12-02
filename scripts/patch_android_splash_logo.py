#!/usr/bin/env python3
"""Remove the upstream logo tile from Android's pre-QML launch splash."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"

splash = UP / "android/res/drawable/startup_screen.xml"
source = splash.read_text(encoding="utf-8")
logo_item = '''    <item
        android:width="96dp"
        android:height="96dp"
        android:gravity="center"
        android:drawable="@drawable/bedrockmap" />
'''
if logo_item in source:
    source = source.replace(logo_item, "", 1)
elif 'android:drawable="@drawable/bedrockmap"' in source:
    raise SystemExit("Unexpected startup splash logo markup; refusing a partial removal")
splash.write_text(source, encoding="utf-8")

modern = UP / "android/res/values-v31/startup.xml"
source = modern.read_text(encoding="utf-8")
old = '<item name="android:windowSplashScreenAnimatedIcon">@drawable/bedrockmap</item>'
new = '<item name="android:windowSplashScreenAnimatedIcon">@android:color/transparent</item>'
if old in source:
    source = source.replace(old, new, 1)
elif new not in source:
    raise SystemExit("Android 12+ splash icon resource anchor not found")
modern.write_text(source, encoding="utf-8")

print("Removed the logo image from the pre-QML splash on legacy and Android 12+ launch paths.")
