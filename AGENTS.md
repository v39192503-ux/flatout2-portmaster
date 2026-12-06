# FlatOut 2 Android compatibility project

Current goal: an experimental standalone Android ARM64 APK using native static
recompilation, SDL2 and system GLES for the user's current FlatOut2.exe. Obsolete Wine/CPU-translation research is removed from the current worktree;
retain actual native dependency provenance and licenses. All code generation, compilation
and APK building must run on the phone; Selectel is download/transfer storage only.
Project root: `/storage/emulated/0/FlatOut 2`.

## Mandatory restrictions
- Treat `Files/`, including `Files/Savegame`, as read-only. Never execute its BAT
  files or change language archives in place.
- Work only in this project. Do not change DevKit, shared tools, system drivers,
  or other projects. The user installs APKs; do not install them.
- Keep runtime, prefixes, imported game data and saves separate from originals.
- Game inputs remain excluded from Git and public exports. The user authorized a
  private bundled APK on 2026-11-16; include only the local allowlisted game copy,
  never saves, keys or plugins. Do not publish it or call an untested build working.
- Require execution evidence for PE32 on ARM64, graphics, and safe process exit.
  Compilation alone is not acceptance.
- Preserve licensing, source provenance and component version/hash records.

## Navigation
- Read `PLAN.md` before implementation or resuming work; it records current gates.
- Read `reports/assessment.md` for environment, compatibility findings and checks.
- Read `research/` source metadata when selecting/changing upstream components.
- Read `android-prototype/reports/BUILD_REPORT.md` before testing the current native APK.
- Read `android-prototype/native-engine/README.md` before native rebuilds.
- Follow the [shared storage and test rules](../AGENTS.md#storage-and-test-workspaces)
  before building or running tests.
- Project memory is `LEARNING.md` in this directory.

- Read `exports/arm64-technology-v0.4/README.md` before technology reuse. Read
  `research/nfs-underground2-assessment/ASSESSMENT.md` and `LICENSE_REVIEW.md` in
  that directory when resuming NFS research. The user subsequently authorized the
  separate NFSU2 experiment; read NFSU2/AGENTS.md before its implementation.

## App identity
The user selected Android application/package ID `flatout.com` on 2026-11-15.
This corrects the earlier interpretation as a visible label. Use a dedicated
signing key; certificate subject CN may be `flatout.com`.

## Version control and releases
- Keep completed, appropriately checked changes in meaningful commits. Review the
  staged file list/diff and scan for secrets before every commit.
- Tag actual releases; never invent old commits, rewrite history, or publish/push
  without the user's explicit instruction. Preserve nested upstream Git metadata.
- Keep game data, saves, keys/passwords, APKs, archives, caches and large build/
  generated outputs ignored. Retain necessary recovery data. Never commit
  signing material.
- Keep one project copy of each current full APK. Deliver APKs in chat and
  copy them to Download only on request.
- The user authorizes deleting the previous APK for FlatOut 2 or NFSU2 after
  the replacement for that same game has been verified and delivered. Other
  artifact cleanup requires separate authorization.
- Before releases, read the README.md and USER_VALIDATION.md for the stable
  baseline identified in CONTINUE.md. Retain older source tags and release
  records for historical recovery. Keep CHANGELOG.md and the short CONTINUE.md
  current in English. Retain evidence separately.
- Shared-storage UID ownership requires command-scoped Git trust on this phone:
  `git -c safe.directory="/storage/emulated/0/FlatOut 2" ...`. Do not change global
  Git/DevKit configuration. The local Git author is FlatOut 2 Project.

## Independent review

Before completing a substantial task, have one subagent who did not implement the changes review the result. Simple tasks do not require a separate reviewer.

For every independent review, explicitly set `model="gpt-6.2-astra"`, `reasoning_effort="max"`, and `fork_turns="none"`, regardless of the main agent's model or reasoning effort. This project-specific exception applies only to the reviewer. All other subagents follow the general rules. If GPT-6.2 Astra at `max` is unavailable, report that the independent review was skipped. Ask the user before substituting another model or reasoning effort.

Give the reviewer the user's original request, agreed constraints, acceptance criteria, and paths to the relevant changes and test results. The reviewer should inspect the work directly for defects, regressions, missed requirements, and unsupported claims. For each material finding, explain its impact and provide evidence or steps to reproduce it. If no material issues are found, say so. A numerical score is unnecessary.

The main agent owns the final result. Verify each finding, fix confirmed defects, and rerun the affected checks. Explain any material finding that remains unresolved. Once the acceptance criteria are met and material findings are addressed, finish the task.
