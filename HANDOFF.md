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

## Git
- Base f2606c0; GameData Zoom b5c183f; HANDOFF etapa 1 e2c3c8e.
- Sem remoto; nenhuma publicação/push realizado.
- Identidade local: Ryan <ryan@localhost>.
- GitHub CLI autenticado como v39192503-ux; nunca solicitar/salvar credenciais.

## Build Zoom confirmado
- FlatOut2.exe: 3,004,832 bytes; MD5 1f8cae2b47276ca134750ba438aa35ca.
- d3dx9_30.dll: 2,388,176 bytes; SHA-256 5edeed79f2359527a55b8189cfa8b9b121cd608d44eead905a0f3436938ad532.
- data.bfs 2,473,174,138; langpack.bfs 606,759; zoom_platform.bfs 751,903,850 bytes.

## Estado da etapa 2 ajustada (CI)
- PC tem JDK 17, Git, gh e adb; C: livre ~47.9 GB. Não instalar SDK/NDK/Zig localmente.
- Fork: worktree ~12.53 MB, .git ~2.9 MB; sem libmain.so, sem jniLibs e sem manifesto de geração Zoom.
- build_pc_debug.py compila Java/resources e só inclui libs se fornecidas; SDLActivity carrega libmain.so.
- native-engine exige código gerado genuíno/hash-verificado para EXE/D3DX exatos para linkar libmain.so. Não há libmain.so Zoom disponível; binário antigo não deve ser reutilizado.
- Launcher ainda inicia BundledGame/importação de jogo embutido; SAF externo ainda não está ligado. APK sem BFS exige concluir fluxo de pasta externa/remover BundledGame.
- Portanto, workflow de APK funcional + Release CI está BLOQUEADO até decidir como o libmain.so Zoom entra no pacote sem violar a regra de não enviar .so/insumos ao GitHub/Actions sem autorização.
- Opção A: gerar libmain.so localmente e montar/assinar o APK localmente usando o launcher compilado no CI; Release automático no CI não recebe o .so.
- Opção B: transferir insumos derivados do jogo como artefato privado criptografado e autorizado, para CI montar/assinar e publicar o APK.
- Não criar repo remoto, workflow, secrets, tag ou Release antes da decisão técnica e da revisão da lista do primeiro push.
- Plano GitHub Free: US$12/mês de crédito computacional incluído (não quota fixa de minutos; runner Linux 2-core custa US$0.006/min, equivalente a ~2,000 min se usado só nele); 500 MB artefatos compartilhados com Packages; cache 10 GB/repo. Ver docs oficiais.

## Segurança e preservação
- Nunca enviar exe, BFS, guest C gerado, .o, .so ou recovery tarball ao repo/Actions sem autorização explícita; APK final sem BFS/jogo.
- Keystore fora do Git, via Secret base64; nunca commitar.
- Repo privado; não alterar visibilidade. Antes do primeiro push, mostrar todos os arquivos e pedir confirmação.
- Preservar projeto original, build do jogo, source, APK original, recovery e commits; não apagar nada sem confirmação.
- HANDOFF <=80 linhas; uma etapa por vez; testar e aguardar aprovação.

## Próximo passo
Aguardar escolha explícita entre A (build/empacotamento final local) e B (artefato privado criptografado autorizado). Só então desenhar workflow, revisar allowlist de arquivos, commitar e pedir confirmação antes do primeiro push.
