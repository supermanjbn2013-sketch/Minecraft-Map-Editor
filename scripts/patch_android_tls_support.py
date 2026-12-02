#!/usr/bin/env python3
"""Enable Qt's Android OpenSSL TLS backend and report its runtime capability."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
MAIN = ROOT / "upstream" / "BedrockMap" / "src" / "qml" / "main.cpp"
if not MAIN.is_file():
    raise SystemExit("Upstream Qt application entry point is missing.")
source = MAIN.read_text(encoding="utf-8")
include = "#include <QSslSocket>\n"
if include not in source:
    anchor = "#include <QQuickWindow>\n"
    if anchor not in source:
        raise SystemExit("Could not locate Qt include insertion point.")
    source = source.replace(anchor, anchor + include, 1)
setup = """#if defined(Q_OS_ANDROID)
    // Select the packaged OpenSSL 3 libraries before any Qt Network use.
    qputenv("ANDROID_OPENSSL_SUFFIX", "_3");
#endif
"""
if 'qputenv("ANDROID_OPENSSL_SUFFIX", "_3");' not in source:
    anchor = "int main(int argc, char* argv[]) {\n"
    if anchor not in source:
        raise SystemExit("Could not locate main() for Android TLS initialization.")
    source = source.replace(anchor, anchor + setup, 1)
diagnostic = """#if defined(Q_OS_ANDROID)
    LOG_F(INFO, "Qt Android TLS/OpenSSL support: %s", QSslSocket::supportsSsl() ? "available" : "unavailable");
#endif
"""
if "Qt Android TLS/OpenSSL support:" not in source:
    anchor = "    QGuiApplication app(argc, argv);\n"
    if anchor not in source:
        raise SystemExit("Could not locate QGuiApplication initialization.")
    source = source.replace(anchor, anchor + diagnostic, 1)
MAIN.write_text(source, encoding="utf-8")
print("Android OpenSSL suffix and TLS capability diagnostic configured.")
