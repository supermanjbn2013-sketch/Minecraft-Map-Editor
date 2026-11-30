# Local Structure Library

This directory defines the empty starter manifest for the app's future user-managed structure library.

- No structures are bundled by default.
- Users will add their own Bedrock `.mcstructure` files from device storage.
- Imported files must be copied into persistent app-private storage; the library must not depend on temporary picker URIs or external source files remaining in place.
- Each saved entry will retain a stable ID, display name, category, relative file path, byte size, and import timestamp.
- The app must validate the structure before publishing it in the library and must never create a visible entry for a missing or incomplete file.
- Deleting a library entry removes only the app's private copy, never the original file.
- The library is separate from the online `.mcworld` catalog and from the current world's structure placement preview.

The manifest is intentionally empty. Do not add sample entries or fabricated download links.
