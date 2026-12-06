# Personal bundled-game extraction

Production code: `../../app/src/flatout/com/BundledGame.java`.
No third-party APK runtime dependency is added: Context, AssetManager, org.json,
SHA-256 and raw Inflater are Android/Java platform APIs.

## Launcher API

- `BundledGame.inspect(Context)` returns a Manifest, or null only if the manifest
  asset is absent. A present but malformed manifest throws an actionable error;
  it must never silently show an import-folder fallback.
- `BundledGame.prepare(Context, Progress, Cancel)` returns only after full checked
  extraction and GameData.check. Progress.update(name, completedBytes, totalBytes)
  runs on the caller's thread; the launcher must marshal UI updates. Cancel has
  `boolean cancelled()`. Preparation belongs on one background worker.
- Existing `files/game` passes GameData.check before all manifest/asset activity.
  It is kept unchanged, including Savegame. Invalid existing game throws without
  replacing anything. Do not present a partially prepared stage as ready.

## Manifest version1

Asset path: `bundled-game/manifest.json` (UTF-8; maximum1MiB).

```json
{"version":1,"files":[{"name":"FlatOut2.exe","size":2990080,"sha256":"64 lowercase hex characters","chunks":[{"asset":"bundled-game/0000.bin","encoding":"deflate-raw","size":2990080,"sha256":"64 lowercase hex characters","compressed_size":1234567,"compressed_sha256":"64 lowercase hex characters"}]}]}
```

All eight GameData.REQUIRED entries must occur exactly once. `extra.bfs` is the
only optional ninth entry. Savegame and all other names are rejected. Chunk
asset names match `bundled-game/[A-Za-z0-9_-][A-Za-z0-9._-]*.bin`, without `..`.
Encodings are `stored` and `deflate-raw`. Each raw chunk is at most64MiB; each
compressed asset is at most256MiB; at most10000 distinct chunks; total files at
most4GiB. Sizes must be positive integer JSON values, with chunk lengths summing
to the file length. Both compressed and decompressed SHA256 are checked while
streaming; final file SHA256 is checked independently. Raw inflate rejects
truncation, trailing bytes, dictionaries and output beyond declared bounds.

## Staging and saves

Own stage: internal `files/bundled-game-v1`. Verified complete files resume;
incomplete `.part` restarts. Existing unrelated stage names or nonempty stage
Savegame cause an error. The stage never receives save assets. Fresh Savegame
is created only for a new game. Existing prepared files are hashed before reuse.
Remaining extraction requires usable space plus64MiB reserve. Each final file
is flushed/synced before its rename; the full stage is renamed atomically to
`files/game` only after all hashes and supported EXE/DLL identity pass. Production
identity uses unchanged real GameData constants/methods. No3GB game copy was made
for component testing. The parent owns actual personal asset generation/APK.

## Newly checked

Actual API35 Android SDK compile with unchanged production GameData passed:
`api35-compile.json`. Native-phone JVM synthetic extraction fixtures passed23
checks: `test-result.json`. Cases include success with stored/raw-deflate chunks,
existing-game/save preservation and zero asset opens, invalid-game refusal,
cancel/resume and completed-file reuse, per-compressed/per-raw/wholefile checksum
failure, missing/truncated/trailing chunks, path traversal/Savegame rejection,
size/manifest bounds, malformed JSON and fractional sizes.

Test Context and AssetManager are in-memory/file-backed stubs. Test GameData uses
10-byte synthetic identity, explicitly distinct from real production EXE/DLL.
JSON-java20240303 is a pinned test-only dependency with source URL/hash/license
under `test-dependencies/`; it is not packaged. No Activity, installed APK,
production3GB extraction, disk-full failure or process-death durability test ran.
Space checks are implemented but were not exercised by exhausting phone storage.
