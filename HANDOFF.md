# HANDOFF - FlatOut 2 Android, fork Zoom 18764761
Atualizado: 2026-12-06 (fim da etapa 1: comparação com portmaster)

## Objetivo
Fork do port Android de FlatOut 2 (v0.7.34, abandonado) com suporte ao build Zoom
"FlatOut.2.Build.18764761"; jogo carregado por pasta externa via launcher (nao dentro do APK);
launcher em en e pt-BR (hoje esta em russo, strings embutidas no Java).

## Caminhos (PC do Ryan, Windows)
- Entradas (SO LEITURA): C:\Users\PICHAU\Downloads\Demos STEAM NO DRM\projetos\
  - FlatOut2-0.7.34-sources\FlatOut2-0.7.34 (source original)
  - FlatOut2-Release (APK v0.7.34 com jogo, extract-game.py, recovery\*.tar.gz, signing\)
  - FlatOut.2.Build.18764761 (jogo Zoom)
- Trabalho: C:\Users\PICHAU\fo2-work\fork (git, branch zoom-18764761, sem remoto ainda)
- Referencia: C:\Users\PICHAU\fo2-work\pm (clone de badcats72/flatout2-portmaster, v2.3.0)

## Ferramentas
Desktop Commander (device DESKTOP-OJIG8SC), java17, apktool, git, gh, python 3.15, cmake, ninja,
pyelftools, pefile. FALTAM: zig, pcrecomp, NDK/SDK, apksigner, jadx, Ghidra (nao instalar Ghidra ainda).
Sem `file/readelf/strings` nativos: usar python (pyelftools).

## Decisoes
- Ghidra so se o gerador do portmaster falhar com o exe Zoom.
- Nao subir ao GitHub: libmain.so, C gerado, arquivos do jogo, .o, APKs com jogo.
- Release publica so apos confirmacao do Ryan.
- Fork local copiado SEM build/, releases/, reports/, research/ do original (9,6 MB).

## Achados (etapa 1)
- Port atual: recompilacao estatica (pcrecomp) do exe antigo; launcher Java sem Gradle; build por scripts
  em android-prototype/tools; nativo em native-engine/android_entry.cpp (chdir no dir do jogo).
- GameData.java: exige FlatOut2.exe (2990080 B, MD5 40078c35...), d3dx9_30.dll (SHA 5edeed79...),
  fo2a/b/c.bfs, patch1.bfs, filesystem. Jogo em getFilesDir()/game.
- Exe Zoom: 3004832 B, MD5 1f8cae2b47276ca134750ba438aa35ca = EXATAMENTE o exe que o portmaster
  v2.3.0 suporta (BUILD.md/NOTES.md). d3dx9_30.dll Zoom = mesma SHA do nosso.
- Zoom usa data.bfs + zoom_platform.bfs + langpack.bfs (filesystem lista os 3).
- Portmaster trata fo2_zoom.dll (export ZOOM_Init) com stub; steam_api.dll e dxwrapper.dll/d3d9.dll
  NAO usados (runtime proprio D3D9->GLES). Ver NOTES.md secao 1.
- fo2.aarch64 do portmaster: ELF Linux dinamico (libSDL2, libGLESv2, glibc), nao roda no Android.
- Pipeline portmaster: catalog.ps1 + catalog_module.ps1 (pcrecomp) -> lw.ps1 -> make_exe_profile.py
  -> build_guest.ps1/build_host.ps1 (Zig). Nosso gerador usa pcrecomp 35548b8d + 14 patches NFS.
- Strings russas: 2176 em 18 arquivos Java (LauncherActivity 510, SaveTransfer 373, BundledGame 218...).

## Feito
- Etapa 1 (analise) completa. Fork local criado, branch zoom-18764761.

## Proximo passo exato
1. Instalar zig e clonar pcrecomp; rodar catalog.ps1 com o exe Zoom em fo2-work\lift.
2. Em paralelo: extrair strings do launcher para res/values e values-pt-rBR; GameData para Zoom.

## Build (a definir)
Ainda nao ha build funcional no PC. Scripts originais: android-prototype/tools/build_local.py,
package-bundled-apk.py, repack-launcher-resources.py. Requer NDK29 e apksigner.

## Erros conhecidos
- Console do PC mostra '?' em strings russas (so exibicao; arquivos sao UTF-8).
- O README do original cita sources.zip; o source esta extraido na pasta de entrada.

## Regras do prompt
Respostas curtas; uma mudanca por vez compilando; nunca pedir/salvar credenciais (gh auth login
e do Ryan); confirmar antes de push/release; nao subir jogo; nao apagar originais; pedir
confirmacao antes de apagar qualquer coisa; HANDOFF.md <= 80 linhas, sem segredos; commitar.
