#!/usr/bin/env python3
"""Source contract audit for Android HTTPS catalog support."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
source = (ROOT / "upstream" / "BedrockMap" / "src" / "qml" / "main.cpp").read_text(encoding="utf-8")
for required in (
    "#include <QSslSocket>",
    'qputenv("ANDROID_OPENSSL_SUFFIX", "_3");',
    "QSslSocket::supportsSsl()",
    "Qt Android TLS/OpenSSL support:",
):
    if required not in source:
        raise SystemExit(f"Android TLS setup missing: {required}")
print("Android TLS source contract passed.")
