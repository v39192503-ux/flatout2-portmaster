# HANDOFF - FlatOut 2 Android / Zoom Platform
Atualizado: 2026-12-07

## Objetivo e preservacao
- Compatibilidade Android com FlatOut 2 Zoom Platform build 18764761.
- GameSpy online/LAN e multiplayer funcional fora do escopo.
- Preservar projeto original v0.7.34, build Zoom, fontes, APK original, recovery e historico. Nunca apagar sem listar candidatos/tamanhos e pedir confirmacao.
- Fork local: C:\Users\PICHAU\fo2-work\fork; branch zoom-18764761; sem remote configurado, sem push/publicacao.
- Projeto original: C:\Users\PICHAU\Downloads\Demos STEAM NO DRM\projetos\FlatOut2-0.7.34-sources\FlatOut2-0.7.34
- Build Zoom: C:\Users\PICHAU\Downloads\Demos STEAM NO DRM\projetos\FlatOut.2.Build.18764761
- PortMaster v2.3.0: C:\Users\PICHAU\fo2-work\pm

## Entradas protegidas / build
- EXE Zoom: 3,004,832 bytes; MD5 1f8cae2b47276ca134750ba438aa35ca.
- d3dx9_30.dll: 2,388,176 bytes; SHA-256 5edeed79f2359527a55b8189cfa8b9b121cd608d44eead905a0f3436938ad532.
- data.bfs 2,473,174,138; langpack.bfs 606,759; zoom_platform.bfs 751,903,850 bytes.
- Opcao A autorizada: guest C, .o, .so e libmain.so somente locais. Nunca enviar EXE/BFS/guest C/.o/.so/libmain.so/recovery a GitHub ou Actions, nem criptografados. APK sem BFS/arquivos do jogo.
- Workflow CI Android foi preparado localmente em .github/workflows/android-launcher-check.yml; sem push, Secrets, tags ou Releases. Antes de qualquer push, mostrar a lista completa e pedir confirmacao. Repo permanece privado e sem remote configurado.

## Launcher / arquivos do jogo
- Launcher seleciona pasta externa com ACTION_OPEN_DOCUMENT_TREE + MANAGE_EXTERNAL_STORAGE (Android 11+), valida o caminho Zoom e nao importa/copia dados do jogo.
- GameActivity valida pasta antes de recuperar saves; SDL argv[1] recebe caminho externo; android_entry.cpp faz chdir.
- Removidos BundledGame.java, CareerArchive.java e fluxo de copia/importacao. Assets sem BFS/EXE/DLL/O/SO.
- Java 30 fontes, AAPT2, Manifest/XML e git diff --check passaram anteriormente; APK/debug e teste no telefone ainda nao feitos.

## Runtime e versoes fixadas
- Lifter: pcrecomp commit HEAD 8a85813aa5eb3ee28574cab1042993be09ee5866, em work\zoom-18764761\pcrecomp (worktree detached). O worktree so altera tools/lift/lift32.py com overlay FCOMI/FCMOV; HEAD base permanece fixo.
- Runtime ABI canonico para Android: headers de android-prototype/dependencies/pcrecomp-compatible, exatamente os hashes ja exigidos por build_local.py: recomp_types.h 2e1383dd4e67b0d192959ab20ecd48d281a71a9055fc96b11c37d491e1122d79; recomp_simd.h 3b893409363bd897aab32947a35330c1aa8fc6f1531bbc9e445c6578e2e31726.
- Nao usar os headers do worktree pcrecomp HEAD como runtime Android (hashes e6bd64d3... e 71399dfd...): eles nao sao o ABI esperado pelo build_local.py/arm64_guest.h. Nao misturar os dois conjuntos.
- O header Android canonico fornece RECOMP_TLS_STRUCT, RECOMP_X87_WINDOW, g_st_i64, recomp_eflags e simd_comi_eflags. arm64_guest.h ainda precisa incluir recomp_simd.h para o novo helper; patch de overlay preparado em work\zoom-18764761\runtime-overlay.patch, sem alterar a copia de referencia PortMaster.
- Zig 0.17.1, NDK r29 (29.0.14206865), Build Tools 37.0.0, Android API 35 e JDK 17 ja existiam; nenhuma instalacao global/PATH alterado. Hashes oficiais dos ZIPs conferidos. Assinatura minisign do Zig continua NAO verificada.

## Lift Zoom apos FCOMI/FCMOV - 2026-12-07
- Teste minimo de emissao: 24 fixtures FCOMI/FUCOMI/FCOMIP/FUCOMIP e FCMOVB/FCMOVNB, indices ST(0/1/3/7): 24/24 PASS, zero RECOMP_UNIMPL; FCMOV copia tambem o shadow int64.
- Relift completo usando catalog Zoom existente: 16,034 funcoes, 41 chunks, 5,278,695 linhas, 0 lift failures, 66 s. Gen em work\zoom-18764761\gen, 48 arquivos, 264.44 MiB.
- RECOMP_UNIMPL final: int=16, aam=1, override=1 (004C8890); fcomi=0, fcmovb=0, fcmovnb=0.
- lw.ps1 PASS: 4,738 call sites anotados, 3,669 funcoes no esquema LW, 141 funcoes float; nfs_lw.h e analise regenerados apos o relift.
- Config PortMaster contem 14 VAs de hook; geracao incluiu 40 chamadas RECOMP_HOOK para os 14 VAs distintos. Os 14 patches antigos especificos do EXE/runtime nao foram aplicados. Somente hooks/override Zoom do PortMaster foram usados.
- INT: 16 instrucoes INT 6 em handlers dentro do dispatch aritmetico; funcao 0x613457 mascara EAX com 0x3f e salta por tabela indireta de 64 entradas em 0x6841AE. Entradas da tabela apontam para handlers INT6: potencialmente alcancaveis por dispatch indireto; manter fail-fast, nao ignorar.
- AAM: uma instrucao em 0x64A240. Sem caminho direto encontrado; unica referencia literal encontrada e o campo Data1 de um GUID em .rdata 0x6612D0. Provavel alias de dados/falso positivo, mas nao provado inalcançavel; manter fail-fast ate exclusao comprovada.

## Video / build local
- Hook 0x00451386 esta na config PM e aparece no C gerado. android_entry.cpp agora usa videos=0 por padrao; --videos=1 e opt-in explicito. Hook limpa 0x8DA61C quando FO2_VIDEOS=0.
- Override 0x004C8890 mapeado em as2_native.c para fo2_video_decode_frame. PM fo2_video.c tenta carregar libavcodec 61/60/59/58 e libavutil 59/58/57/56 dinamicamente; nenhuma dessas bibliotecas esta incluida no runtime local. VP3/FFmpeg fica para etapa futura.
- WSL2 e Ubuntu 24.04 estao instalados; a distribuicao inicia como WSL2, mas o OOBE ainda aguarda criacao manual do usuario Linux. Nenhuma credencial foi criada pelo assistente. build_local.py usa fcntl, /proc, /proc/meminfo e resource/os.wait4; compilacao nativa local segue bloqueada ate concluir o OOBE e preparar o ambiente.
- Nenhum .o/.so/.apk criado; nenhum teste no celular. Todos os artefatos e scripts de analise ficam em work/ (gitignore confirmado). C: 44.29 GB livres; limite de parada 20 GB.

## GitHub Actions - validacao de launcher
- Workflow .github/workflows/android-launcher-check.yml usa ubuntu-latest, JDK 17, Android API 35 e Build Tools 37.0.0; valida arvore/XML, compila recursos AAPT2 e 30 fontes Java.
- android-prototype/tools/ci_check_source.py falha se houver BFS/EXE/DLL/O/SO/APK/AAB/keystore ou diretorios work/recovery/generated-guest rastreados.
- Sem compilacao C/C++, geracao guest, assinatura/empacotamento APK, artefatos Actions ou envio de binarios. Teste local equivalente AAPT2 compile/link + javac API35: PASS (30 fontes); guard: 738 arquivos e 8 XML: PASS.
- Fork local continua sem remote; workflow ainda nao foi enviado nem executado no GitHub. A primeira tentativa local usou caminho incorreto de AAPT2 e foi corrigida para a localizacao real; teste final passou.

## Proxima etapa / seguranca
- Antes de compilar, resolver o ambiente POSIX e aplicar o runtime-overlay.patch ao runtime de build isolado; manter flags v0.7.34, jobs <= nucleos-1 e monitorar C: continuamente.
- Sem Unicorn. Se algo falhar, reportar erro curto e causa provavel antes de tentar outra coisa. Atualizar HANDOFF/commitar ao fim de cada sub-etapa e aguardar aprovacao.
- Nenhum teste no telefone sem aprovacao explicita. Nenhuma compilacao nativa foi iniciada nesta etapa.
