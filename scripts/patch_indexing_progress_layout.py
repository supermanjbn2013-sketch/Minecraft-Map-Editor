#!/usr/bin/env python3
"""Fix narrow-phone indexing progress text clipping and numeric formatting."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"
path = UP / "src/qml/OpenWorldPage.qml"
source = path.read_text(encoding="utf-8")

old_width = '                width: Math.min(parent.width - 96, 520)\n'
new_width = '                width: Math.max(0, Math.min(parent.width - 48, 520))\n'
if new_width not in source:
    if old_width not in source:
        raise SystemExit("Loading column width patch context not found")
    source = source.replace(old_width, new_width, 1)

old_heading = '''                    font.pixelSize: Theme.fontHuge
                    horizontalAlignment: Text.AlignHCenter
'''
new_heading = '''                    font.pixelSize: Math.min(Theme.fontHuge, Math.max(Theme.fontLarge, width / 9.0))
                    horizontalAlignment: Text.AlignHCenter
                    wrapMode: Text.WordWrap
'''
if new_heading not in source:
    if old_heading not in source:
        raise SystemExit("Index heading patch context not found")
    source = source.replace(old_heading, new_heading, 1)

old_stats = '''                    text: session && session.indexLoading ? qsTr("Scanned keys: %1   Chunks: %2").arg(
                                                                session.scannedKeys).arg(session.indexedChunks) : qsTr(
                                                                "Please wait...")
                    color: Theme.muted
                    font.pixelSize: Theme.fontMedium
                    horizontalAlignment: Text.AlignHCenter
'''
new_stats = '''                    text: session && session.indexLoading ? qsTr("Scanned keys: %1\\nChunks: %2").arg(
                                                                Number(session.scannedKeys).toFixed(0)).arg(
                                                                Number(session.indexedChunks).toFixed(0)) : qsTr(
                                                                "Please wait...")
                    color: Theme.muted
                    font.pixelSize: Theme.fontMedium
                    horizontalAlignment: Text.AlignHCenter
                    wrapMode: Text.WordWrap
'''
if new_stats not in source:
    if old_stats not in source:
        raise SystemExit("Index progress statistics patch context not found")
    source = source.replace(old_stats, new_stats, 1)

path.write_text(source, encoding="utf-8")
print("Indexing progress layout fixed: responsive heading, wrapped text, integer counts.")
