# Android VP3 menu-video runtime

This directory contains genuine, locally built FFmpeg7.1.1 ARM64 libraries for the existing FlatOut2 VP3 AVI adapter. All downloads, source processing, compilation and decoding ran on the phone. There was no server computation, shared tool installation, original game-data modification or APK installation.

## Ready artifacts

Package **only** these libraries in the app's arm64-v8a native-library directory, alongside the existing libraries:

| Library | Bytes | SHA-256 |
| --- | ---: | --- |
| `build/libs/libavcodec.so` |365472|`96f0c24aadbd69cec4f5336feaddb1f630ebfa9cb532219f9e673c2cfaa445a3`|
| `build/libs/libavutil.so` |694784|`06a0fd4ddab41d2b833b96e790602c9b1d7952844c01641b6511999e3b228f69`|

SONAMEs are `libavcodec.so` and `libavutil.so`. Codec needs util+libc; util needs libm+libc. Every ELF PT_LOAD alignment is16384 and neither ELF contains RPATH/RUNPATH. The libraries were linked with `-z defs`. `reports/libraries.json` records the checks, configuration and actual loaded license string. Only the VP3 decoder is enabled; native probes confirm h264/vp8/vp9/theora decoders are absent. This first build uses portable C, with FFmpeg assembly disabled.

FFmpeg source archive: `downloads/ffmpeg-7.1.1.tar.xz`, downloaded over HTTPS from `https://ffmpeg.org/releases/ffmpeg-7.1.1.tar.xz`, SHA-256 `733984395e0dbbe5c046abda2dc49a5544e7e0e1e2366bba849222ae9e3a03b1`. The archive is retained; a PGP signature was not verified. Source is preserved in `source/ffmpeg-7.1.1`. License and notices are in `licenses/COPYING.LGPLv2.1` and `licenses/LICENSE.md`; actual decoder reports LGPL2.1-or-later. GPL/nonfree features are disabled. Preserve the source, build configuration and notices when distributing; follow [FFmpeg's official guidance](https://ffmpeg.org/legal.html).

## Actual verification

`probe_vp3.c` uses the genuine FFmpeg public headers and API. `test_vp3.py` loads the real shared libraries on Android and decodes **601 sequential frames** from the user's actual `data/video/bg_main.avi`; **599 output-frame SHA-256 hashes differ**. A run including four Python PNG conversions took1.88seconds, not a sustained in-game FPS measurement. Probe used one decoder thread, matching the app's requested power policy. Results and all frame hashes are in `reports/vp3-decode-probe.json`.

The source AVI is320x240, VP31,30FPS,2438frames. Frame300 visibly shows the animated silver car missing from the black menu background. The AVI SHA-256 is `66150d40ec1f6c0f21089a18a8c57e7243bee1a5746178904796149cbb641e56`. Read-only BFS extraction used an independent bounded header/Huffman reader with format references downloaded from [synopia/bfs2pack](https://github.com/synopia/bfs2pack); exact offsets/hashes are in `reports/video-assets.json`. `Files/` was only read. `private-game-videos/` contains proprietary test data and must **never** be packaged or published.

The official-header ABI probe validates codec_tag offset28; AVPacket data24/size32; AVFrame data0/linesize64/extended_data96/width104/height108/nb_samples112/format116; pixel formats0/12 and packet padding64. Runtime versions are avcodec61.19.101 and avutil59.39.100. This is exact-version evidence, not permission to accept arbitrary FFmpeg libraries.

## Native integration handoff

The video-only additions to `../native-engine/stage_integration.py` are complete and frozen for the parent agent's engine build. Original pinned port files and its base inventory remain unchanged. A fresh isolated stage passed original138-file hash verification; eleven files differ overall, including the prior integration patches and the new video patch. `reports/stage-record.json` contains every original/new SHA and exact replacement.

Android's adapter first probes the unversioned packaged names and rejects versions other than the verified pair. It uses real `av_new_packet`/`av_packet_unref` allocation and copies the guest packet into FFmpeg-owned, zero-padded memory. This avoids assuming that guest queue memory supplies the required trailing64zero bytes. The verified existing ABI prefixes remain version-guarded. Android defaults to two decoder threads, clamps an explicit setting to1–2, and respects `FO2_VIDEO_THREADS=1`. Other platform paths retain their existing behavior. The genuine staged `fo2_video.c` passed a native object compile with the actual engine's definitions/includes/options; command and exit0 are in `reports/staged-video-compile.json`.

The parent can preload util, then codec, before main, enable `FO2_VIDEOS=1`, and retain `FO2_SKIP_LOGO=1`. Setting the switch without the libraries never supplied a decoder. A new engine link, APK verification and user check of actual animated menu playback are still required. This directory proves native decoding and adapter object compilation, not installed-app playback or renderer correctness.

## Build reproduction and tool constraints

Native Clang21.1.8/ld.lld come from the existing task cache `flatout2-local-toolchain-20261115`; target is `aarch64-linux-android29`, with the project's NDK29 ARM64 target sysroot and explicit Clang resource directory. Additional executable artifacts live only in the dedicated `flatout2-video-runtime-tooling` app-private cache because shared storage is noexec and cannot create symlinks. Final artifacts/evidence live in this project. This is a task-local, **unregistered** tool setup.

PATH and the DevKit catalog had no Make. Genuine GNU Make4.4.1 was bootstrapped from `https://ftp.gnu.org/gnu/make/make-4.4.1.tar.gz`, SHA-256 `dd16fb1d67bfab79a72f5e8390735c49e3e8e70b4945a15ab1f81ddb78658fb3`. Its original source is preserved. Configure uses native cross flags, no NLS/Guile. Generated config disables USE_POSIX_SPAWN, selecting Make's existing fork/exec implementation because Android lacks confstr(_CS_PATH). The copied bootstrap links the actual gnulib objects directly instead of archiving them, since native ar is unavailable. `reports/make-bootstrap-direct.sh` records that small bootstrap adaptation. Native `make --version` passes. GNU Make is a GPLv3 build tool and is **not** included in the app or linked into FFmpeg.

The initial FFmpeg configure arguments are in `reports/ffmpeg-configure-command.json`. FFmpeg uses only avcodec+avutil with VP3, no programs/network/format/device/filter/scaler/resampler/postproc/static libraries/autodetection/debug/assembly. Host compiler explicitly uses the same native compiler. Native Make runs with `SHELL=/system/bin/sh`, `-j4`. Its generated build configuration then adds `-Wl,-z,max-page-size=16384 -fno-termux-rpath -fno-rtlib-add-rpath`; the native compiler otherwise injects an unwanted private sysroot RUNPATH. Final `reports/build-configuration/ffbuild/config.mak` is authoritative. `ar/ranlib/nm/strip=true` configure settings are unused by this shared-only, unstripped build; no substitute archive/link implementation was used.

For shared storage, a private symlink overlay points to unchanged FFmpeg source except its genuine ffbuild/*.sh files are copied unchanged with execute permission. The source/config headers remain unchanged. Run the real libversion.sh through the shell to populate libavcodec/libavutil version metadata before Make; an earlier failed noexec attempt left empty generated version files, which were corrected. Actual symbol-version maps use major61/59. Full build and configuration diagnostics are retained in `reports/`.

`reports/provenance.json` records source, libraries, license files, probe sources and integration script hashes. The native decoder probe can be repeated with `python3 android-prototype/video-runtime/test_vp3.py` while the retained app-private probe cache exists. Compiler/linker configuration, generated headers and direct-bootstrap recipe are retained for rebuilding that cache.

## Retention

The first extraction copied all14 AVI entries before the menu asset was identified. Thirteen other task-owned AVI copies total1,164,045,388bytes; originals are untouched. Parent explicitly requested retaining them for now. Optional future cleanup may remove only those thirteen copies after separate authorization, retaining bg_main, the metadata, probe results and chosen frames. Nothing was deleted.

The adapter's exact dynamic-context setup also passed a separate native API probe for both one and two threads: codec_tag at verified offset28, av_opt_set(video_size320x240), av_opt_set(threads), and avcodec_open2. See `reports/adapter-options-probe.json`.

The old VIDEOS0 setting cannot permanently suppress the new menu merely through its guest RAM flag. Current EXE bytes prove EBX=1 at0x4511B4; at0x451377–451380, a zero flag0x8DA61C is replaced by EBX before hook0x451386. A nonzero flag skips that write. The normal initialization therefore restores it before the hook. `reports/menu-enable-initialization.json` records the actual read-only EXE bytes, file offsets and SHA; no hook change is needed.
