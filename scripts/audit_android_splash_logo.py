#!/usr/bin/env python3
"""Verify the pre-QML Android splash no longer paints the boxed logo."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"
legacy = (UP / "android/res/drawable/startup_screen.xml").read_text(encoding="utf-8")
modern = (UP / "android/res/values-v31/startup.xml").read_text(encoding="utf-8")
values = (UP / "android/res/values/startup.xml").read_text(encoding="utf-8")
manifest = (UP / "android/AndroidManifest.xml").read_text(encoding="utf-8")

checks = {
    "splash background retained": "@color/startup_background" in legacy,
    "legacy splash contains no app-logo image": "@drawable/bedrockmap" not in legacy,
    "Android 12+ splash icon is transparent": '<item name="android:windowSplashScreenAnimatedIcon">@android:color/transparent</item>' in modern,
    "native splash matches cinematic intro": '<color name="startup_background">#172b22</color>' in values,
    "system bars use matching dark launch colors": '<item name="android:windowLightStatusBar">false</item>' in values and '<item name="android:windowLightNavigationBar">false</item>' in values,
    "Qt splash still points to the logo-free drawable": 'android.app.splash_screen_drawable' in manifest and '@drawable/startup_screen' in manifest,
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("Android splash logo audit failed: " + ", ".join(failed))
print(f"Android splash logo removal passed {len(checks)} checks.")
