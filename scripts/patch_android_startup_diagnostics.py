#!/usr/bin/env python3
"""Show and share Java-level Android startup failures instead of silently exiting."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACTIVITY = ROOT / "upstream" / "BedrockMap" / "android/src/io/github/hhhxiao/bedrockmap/BedrockMapActivity.java"

source = ACTIVITY.read_text(encoding="utf-8")
old = """    @Override
    public void onCreate(Bundle savedInstanceState) {
        setIntent(asFileViewIntent(getIntent()));
        super.onCreate(savedInstanceState);
    }
"""
new = """    @Override
    public void onCreate(Bundle savedInstanceState) {
        try {
            setIntent(asFileViewIntent(getIntent()));
            super.onCreate(savedInstanceState);
        } catch (Throwable failure) {
            showStartupFailure(failure);
        }
    }

    /**
     * A Java exception during Qt startup otherwise looks like an unexplained
     * instant close to the user. Keep the diagnostic on-screen and make it
     * copyable/shareable directly from the phone; no PC or ADB is required.
     */
    private void showStartupFailure(Throwable failure) {
        java.io.StringWriter buffer = new java.io.StringWriter();
        failure.printStackTrace(new java.io.PrintWriter(buffer));
        final String report = "Minecraft Map Editor startup failure\\n"
                + android.os.Build.MANUFACTURER + " " + android.os.Build.MODEL
                + " / Android " + android.os.Build.VERSION.RELEASE + "\\n\\n"
                + buffer.toString();

        try (java.io.FileOutputStream stream = openFileOutput("startup-failure.txt", MODE_PRIVATE)) {
            stream.write(report.getBytes(java.nio.charset.StandardCharsets.UTF_8));
        } catch (Throwable ignored) {
            // The on-screen report remains available if private storage fails.
        }

        android.widget.LinearLayout layout = new android.widget.LinearLayout(this);
        layout.setOrientation(android.widget.LinearLayout.VERTICAL);
        int padding = (int) (20 * getResources().getDisplayMetrics().density);
        layout.setPadding(padding, padding, padding, padding);

        android.widget.TextView heading = new android.widget.TextView(this);
        heading.setText("The app could not start");
        heading.setTextSize(22);
        heading.setTypeface(null, android.graphics.Typeface.BOLD);
        layout.addView(heading);

        android.widget.TextView instructions = new android.widget.TextView(this);
        instructions.setText("A startup error was captured. Use Share report or Copy report and send the text in ChatGPT.");
        instructions.setTextSize(15);
        layout.addView(instructions);

        android.widget.ScrollView scroll = new android.widget.ScrollView(this);
        android.widget.TextView details = new android.widget.TextView(this);
        details.setText(report);
        details.setTextIsSelectable(true);
        details.setTextSize(12);
        scroll.addView(details);
        android.widget.LinearLayout.LayoutParams scrollParams =
                new android.widget.LinearLayout.LayoutParams(
                        android.view.ViewGroup.LayoutParams.MATCH_PARENT, 0, 1);
        scrollParams.topMargin = padding;
        scrollParams.bottomMargin = padding;
        layout.addView(scroll, scrollParams);

        android.widget.Button copy = new android.widget.Button(this);
        copy.setText("Copy report");
        copy.setOnClickListener(view -> {
            android.content.ClipboardManager clipboard =
                    (android.content.ClipboardManager) getSystemService(CLIPBOARD_SERVICE);
            if (clipboard != null) {
                clipboard.setPrimaryClip(android.content.ClipData.newPlainText("Startup report", report));
                android.widget.Toast.makeText(this, "Report copied", android.widget.Toast.LENGTH_SHORT).show();
            }
        });
        layout.addView(copy);

        android.widget.Button share = new android.widget.Button(this);
        share.setText("Share report");
        share.setOnClickListener(view -> {
            android.content.Intent send = new android.content.Intent(android.content.Intent.ACTION_SEND);
            send.setType("text/plain");
            send.putExtra(android.content.Intent.EXTRA_SUBJECT, "Minecraft Map Editor startup failure");
            send.putExtra(android.content.Intent.EXTRA_TEXT, report);
            startActivity(android.content.Intent.createChooser(send, "Share startup report"));
        });
        layout.addView(share);
        setContentView(layout);
    }
"""
if new in source:
    print("Android startup diagnostics already installed.")
elif old in source:
    ACTIVITY.write_text(source.replace(old, new, 1), encoding="utf-8")
    print("Installed phone-based Android startup error capture.")
else:
    raise SystemExit("BedrockMapActivity onCreate anchor not found; no source was changed.")
