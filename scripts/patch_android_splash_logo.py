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

# Android displays a native launch surface while Qt starts. Match it to the
# first frame of the QML cinematic intro to prevent a white/black flash.
values = UP / "android/res/values/startup.xml"
source = values.read_text(encoding="utf-8")
old_color = '<color name="startup_background">#f4f6f8</color>'
new_color = '<color name="startup_background">#172b22</color>'
if old_color in source:
    source = source.replace(old_color, new_color, 1)
elif new_color not in source:
    raise SystemExit("Android startup background color anchor not found")
source = source.replace('<item name="android:windowLightStatusBar">true</item>', '<item name="android:windowLightStatusBar">false</item>')
source = source.replace('<item name="android:windowLightNavigationBar">true</item>', '<item name="android:windowLightNavigationBar">false</item>')
values.write_text(source, encoding="utf-8")

print("Removed the logo tile and matched the native Android launch surface to the cinematic intro background.")
