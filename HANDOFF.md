# HANDOFF - FlatOut 2 Android / Zoom Platform
Atualizado: 2026-12-07

## Objetivo
Compatibilidade Android com FlatOut 2 Zoom Platform build 18764761.
GameSpy online/LAN e multiplayer funcional fora do escopo.

## Caminhos
- Fork: C:\Users\PICHAU\fo2-work\fork
- Branch: zoom-18764761
- Projeto original v0.7.34 (preservar): C:\Users\PICHAU\Downloads\Demos STEAM NO DRM\projetos\FlatOut2-0.7.34-sources\FlatOut2-0.7.34
- Build Zoom (preservar): C:\Users\PICHAU\Downloads\Demos STEAM NO DRM\projetos\FlatOut.2.Build.18764761
- Portmaster: C:\Users\PICHAU\fo2-work\pm
- Ferramentas: C:\Users\PICHAU\fo2-work\tools

## Git
- Base f2606c0; GameData Zoom b5c183f; HANDOFF etapa 1 e2c3c8e; CI gate aa5165a.
- Sem remoto; nenhuma publicacao/push realizada.
- Identidade local: Ryan <ryan@localhost>; gh autenticado como v39192503-ux.
- Nunca solicitar/salvar credenciais; usuario controla login.

## Build Zoom confirmado
- FlatOut2.exe: 3,004,832 bytes; MD5 1f8cae2b47276ca134750ba438aa35ca.
- d3dx9_30.dll: 2,388,176 bytes; SHA-256 5edeed79f2359527a55b8189cfa8b9b121cd608d44eead905a0f3436938ad532.
- data.bfs 2,473,174,138; langpack.bfs 606,759; zoom_platform.bfs 751,903,850 bytes.

## Etapa 2 ajustada - Opcao A
- Usuario autorizou A; Opcao B expressamente proibida. Nenhum guest C, .o, .so, libmain.so ou insumo nativo deve ir ao GitHub/Actions, inclusive criptografado.
- Launcher usa ACTION_OPEN_DOCUMENT_TREE + MANAGE_EXTERNAL_STORAGE (Android 11+), mapeia somente caminhos POSIX diretos em volumes compartilhados e persiste caminho canonico.
- GameData valida o diretório Zoom; sem fallback getFilesDir()/game e sem copiar jogo para armazenamento privado.
- GameActivity valida pasta antes de recuperar saves; SDL argv[1] recebe caminho externo; android_entry.cpp faz chdir nesse caminho.
- Removidos BundledGame.java, CareerArchive.java e fluxo de importação/cópia; APK assets verificados sem .bfs/.exe/.dll/.o/.so.
- Java 30 fontes compiladas com JDK 17, android.jar API 35 e AAPT2 local; XML de Manifest/recursos PASS; sem instalação de APK ou teste no telefone.
- Commit desta etapa: commit atual da branch zoom-18764761 (ver git log).

## Toolchain local preexistente - NAO INSTALAR/ALTERAR AINDA
- A pasta tools já existia antes desta etapa; não foi criada nem modificada por este trabalho.
- Conteúdo medido: 3.92 GB total; NDK 2.34 GB; Zig 361.4 MB; Build Tools 138.9 MB; platform-35 97.8 MB; pcrecomp e pcrecomp-latest 6.6 MB cada; arquivos ZIP adicionais 1.09 GB.
- Auditoria de origem/integridade concluida na secao seguinte; tools\pcrecomp (038e31cc) e tools\pcrecomp-latest (e3a44f07) permanecem intactos e nao sao usados nesta etapa.
- Versoes observadas: NDK r29 (29.0.14206865), Build Tools 37.0.0, API 35, Zig 0.17.1. O baseline Android 35548b8 foi clonado separadamente em fo2-work\pcrecomp-35548b8.
- JDK 17, Git, gh e adb estao no PC. Nenhuma ferramenta global foi instalada e PATH/variaveis globais nao foram alterados.

## Auditoria toolchain e pcrecomp - 2026-12-07
- PortMaster v2.3.0 tag commit 0c29f63cff6de45da6d1ea821ae560624df11f7c. BUILD.md, README, scripts e submodules nao fixam commit/versao pcrecomp; apenas apontam sp00nznet/pcrecomp e importam ferramentas/API.
- Baseline Android mantido: sp00nznet/pcrecomp commit 35548b8d0fd8aa853da67edcf7cd6134f6b9cdc7 (2026-10-04). Justificativa: e a base exata documentada para os 14 patches/runtime Android; nao e requisito fixado pelo PortMaster.
- Clone oficial isolado: C:\Users\PICHAU\fo2-work\pcrecomp-35548b8; remote oficial; base upstream exata 35548b8; branch local zoom-android-35548b8. Os 14 patches do projeto foram aplicados em ordem apos validar todos os SHA-256; HEAD 8a85813aa5eb3ee28574cab1042993be09ee5866; working tree limpo. Nao reutilizados nem alterados tools\pcrecomp (038e31cc) ou tools\pcrecomp-latest (e3a44f07).
- Licenca pcrecomp MIT; LICENSE SHA-256 A03F354A044F9ACEA7DE6044746EDB9F4D2C811C185ADCC74F985348A36268C9. Permite uso/modificacao/distribuicao do gerador com aviso/licenca; nao concede direitos sobre codigo/dados derivados do jogo.
- pcrecomp e ferramentas Python: compileall tools PASS; import pe_analyze/disasm32/lift32 PASS; selftests 18/19 PASS. emu_unpack selftest bloqueado apenas por dependencia opcional ausente (unicorn); nao necessario para lift. Guest C gerado na etapa 1 abaixo; nenhum .o/.so.
- Zig 0.17.1: zig.zip SHA-256 B03F477A1943673E02ACA0F570E8030DFFD536CE1F45CBC4D3326EC31159562E, confere com index oficial Zig. zig.exe sem Authenticode; assinatura minisign publicada pelo Zig nao foi verificada.
- NDK r29 / 29.0.14206865: ndk.zip SHA-1 AB3BB30FBB9E6903666D60C55D11E78B04E07472, confere com repositorio oficial Google; clang.exe Authenticode Valid (Google LLC).
- Build Tools 37.0.0: bt.zip SHA-1 E9C97E26B5B5678002E9D3FED632C841AE62D99F, confere com repositorio oficial Google; aapt2.exe/zipalign.exe Authenticode Valid (Google LLC).
- Android Platform 35 r02 / API 35 ext 13: platform.zip SHA-1 0BB560A90A7A2CBD0DD8348224D518B638FE7949, confere com repositorio oficial Google; source.properties confirma API 35.
- Resultado: hashes/tamanhos dos quatro arquivos ZIP conferem com os manifests oficiais; nenhum mismatch identificado. Zig nao tem assinatura Authenticode, mas o hash do ZIP bate com o oficial. Ferramentas preexistentes nao foram apagadas nem alteradas.
- Ambiente de testes: Python 3.15.2, capstone 5.0.7, pefile 2024.8.26. Um selftest opcional requer unicorn, ausente; nao instalado globalmente.

## Build nativa / CI / Release
- Ainda nao existe libmain.so Zoom validado; binario antigo nao deve ser reutilizado.
- Etapa 1 guest C (2026-12-07): EXE Zoom MD5 1F8CAE2B47276CA134750BA438AA35CA. Perfil PM v2.3.0: identidade PE e 950 linhas iguais ao perfil regenerado do EXE; config PM incluiu 14 VAs de hook (40 chamadas no C).
- Lift: 16.034 funcoes, 41 chunks C, 5.280.217 linhas, 43 arquivos C (261.08 MiB); 0 lift failures. Pos-processamento lw PASS: 4.738 call sites anotados; 141 funcoes x87 float.
- Avisos: 102 RECOMP_UNIMPL (42 fcomi, 28 fcmovb, 14 fcmovnb, 16 int, 1 aam, 1 override em 004C8890). Exigem implementacao/validacao no runtime; nao e prova de jogo funcional.
- Tempo: catalog+lift 430.5 s; lift interno 63 s; lw 64.1 s; total 494.6 s. Gen final 48 arquivos, 277.3 MB.
- Saida local em fork\work\zoom-18764761 (gitignore work/ confirmado); sem .o/.so/.apk. Nenhum dos 14 patches do runtime do jogo foi aplicado nesta etapa; pcrecomp permanece HEAD 8a85813.
- C: livre apos etapa 1: 44.30 GB (limite de parada 20 GB). Zig minisign continua nao verificada.
- Estimativa de disco: tools existentes 3.92 GB; guest C observado 0.26 GiB; .o ~2-4 GB; staging/scratch/link ~1-2 GB; libmain.so/APK ~0.2-0.5 GB. Total esperado ~8-12 GB; reservar 12 GB. C: livre antes 44.58 GB, apos etapa 1 44.30 GB. RSS de pico historico ~7.5 GiB e RAM, nao disco.
- Opção A: libmain.so e insumos permanecem locais; APK final montado/assinado localmente. Actions somente Java launcher + validações sem conteúdo protegido.
- Release final manual via gh release create, pre-release, APK + .sha256 e notas acordadas; repositório PRIVADO.
- Nenhum workflow, Secret, tag, Release, repo remoto ou push criado. Antes do primeiro push, mostrar lista completa e pedir confirmação.

## Seguranca e preservacao
- Nunca enviar EXE, BFS, guest C gerado, .o, .so, libmain.so ou recovery tarball ao repo/Actions.
- Keystore fora do Git; nunca commitar. APK final sem BFS nem arquivos do jogo.
- Preservar projeto original, build do jogo, source, APK original, recovery e commits; não apagar nada sem confirmação.
- Ao final listar candidatos a limpeza com tamanhos; apagar somente após confirmação.
- HANDOFF <=80 linhas; uma etapa por vez, compilar/testar e aguardar aprovação.
## Auditoria pre-build Zoom - 2026-12-07
- RECOMP_UNIMPL no runtime Android de referencia (`pm/runtime/guest/guest_runtime.cpp`) lanca GuestStop; nao e log-and-continue. Ignorar instrucoes sem semantica nao e seguro.
- 84 avisos x87 continuam no guest C ativo: 42 fcomi, 28 fcmovb, 14 fcmovnb. O pcrecomp CPU tem helper de flags FCOMI, e a variante x87-support tem emissao FCOMI/FCMOV, mas essa variante nao foi aplicada ao lift Zoom; estes sites seguem RECOMP_UNIMPL. Outros: 16 int, 1 aam, 1 override 004C8890.
- PortMaster 004C8890 substitui decode VP3 por FFmpeg dinamico, consome fila e escreve DIB 24-bit; nao e seguro substituir por stub. Fallback minimo e desativar videos via hook 00451386 quando FFmpeg indisponivel.
- `build_local.py` e identico ao v0.7.34 (SHA-256 4EB6E401B8081B75BBD358B11B4C9F96093CE49BE32A415F618C8ECD0638BF5B), mas exige Python POSIX (`resource`, `os.wait4`). Seus hashes de headers correspondem ao pcrecomp-compatible antigo, nao ao HEAD 8a85813; build nao iniciado para evitar mistura incompatível.
- Sub-etapa 2 bloqueada antes da compilacao: nenhum .o/.so/APK criado; nenhum teste no celular. C: 44.3 GB livres. Nenhum patch antigo de runtime foi aplicado nesta auditoria; nenhum push.
