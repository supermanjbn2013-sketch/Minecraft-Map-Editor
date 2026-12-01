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
## Required Qt/Android integration

The production implementation belongs in the active BedrockMap Qt application, not the unused Kotlin prototype.

- Expose the library through the existing AppController QML singleton.
- Use the existing FileUrlDialog and its selectedUrl for Android Storage Access Framework selections. Do not convert a content:// URI to a guessed filesystem path.
- Copy input with the URI-aware io::DocumentIo streaming APIs into a temporary file under app-private storage. Validate the copied file, then atomically publish it under the library directory and update the manifest.
- Keep large file operations off the UI thread. Report progress/errors through the existing application notification/task mechanisms.
- Generate library IDs in the app, sanitize display names independently of source filenames, and never use a manifest-provided path without canonical containment checks under the library root.
- On startup, reconcile manifest entries against files on disk. Ignore incomplete temporary files and report missing/corrupt entries rather than silently recreating them.
- Deletion must validate the resolved path is inside the library root before removing it. Never delete or modify the picker source.
- Selecting an entry must pass its app-private file path into the existing App.openMcstructureFile / structure-preview workflow. Placement into a world remains a separate explicit action.

## Acceptance checks before enabling the UI

1. Import from local storage and Android content:// provider URIs.
2. Import survives app restart and source-file deletion or relocation.
3. Cancelled/failed imports leave no manifest entry and no partial visible file.
4. Duplicate filenames receive distinct IDs and safe stored filenames.
5. Invalid, truncated, or unsupported .mcstructure files are rejected.
6. Deleting an entry leaves the original selected file untouched.
7. Import, list, preview, and delete work without all-files storage permission.
8. Test a large structure without reading the entire file into a single byte array.
