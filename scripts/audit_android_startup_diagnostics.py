#!/usr/bin/env python3
"""Verify the phone-based Android startup diagnostics are present."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
source = (ROOT / "upstream/BedrockMap/android/src/io/github/hhhxiao/bedrockmap/BedrockMapActivity.java").read_text(encoding="utf-8")
required = (
    "catch (Throwable failure)",
    "showStartupFailure(failure)",
    'openFileOutput("startup-failure.txt", MODE_PRIVATE)',
    'copy.setText("Copy report")',
    'share.setText("Share report")',
    "android.content.Intent.EXTRA_TEXT",
    "super.onCreate(savedInstanceState)",
)
missing = [item for item in required if item not in source]
if missing:
    raise SystemExit("Android startup diagnostics are incomplete: " + ", ".join(missing))
print("Phone-based Android startup diagnostics passed.")
