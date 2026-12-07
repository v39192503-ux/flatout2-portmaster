# HANDOFF — FlatOut 2 Android / Zoom Platform
Atualizado: 2026-12-07

## Objetivo
Fork Android de FlatOut 2 compatível com o build Zoom Platform
"FlatOut.2.Build.18764761". Escopo atual: carregar a edição Zoom pelo launcher.
GameSpy online/LAN e multiplayer funcional estão fora do escopo.

## Caminhos
- Fork: C:\Users\PICHAU\fo2-work\fork
- Branch: zoom-18764761
- Projeto original v0.7.34 (preservar): C:\Users\PICHAU\Downloads\Demos STEAM NO DRM\projetos\FlatOut2-0.7.34-sources\FlatOut2-0.7.34
- Build Zoom (preservar): C:\Users\PICHAU\Downloads\Demos STEAM NO DRM\projetos\FlatOut.2.Build.18764761
- Referência portmaster: C:\Users\PICHAU\fo2-work\pm
- Ferramentas futuras: C:\Users\PICHAU\fo2-work\tools

## Git
- Commit-base: f2606c0
- Etapa 1 GameData: b5c183f (commitado)
- HANDOFF atualizado no commit seguinte.
- Sem remoto configurado; não fazer push sem revisão e confirmação.
- Identidade local do repo: Ryan <ryan@localhost>.

## Build Zoom confirmado
- FlatOut2.exe: 3,004,832 bytes; MD5 1f8cae2b47276ca134750ba438aa35ca
- d3dx9_30.dll: 2,388,176 bytes; SHA-256 5edeed79f2359527a55b8189cfa8b9b121cd608d44eead905a0f3436938ad532
- data.bfs: 2,473,174,138 bytes
- langpack.bfs: 606,759 bytes
- zoom_platform.bfs: 751,903,850 bytes
- filesystem também presente; lista os três BFS.

## Feito
- Launcher strings EN + PT-BR (texto russo removido) no commit-base.
- GameData atualizado para identidade do EXE Zoom, arquivos BFS e tamanhos esperados.
- GameData compila com javac 17 usando stubs Android temporários.
- Verificação local dos cinco tamanhos, EXE MD5, DLL SHA-256 e git diff --check: PASS.
- Ainda NÃO houve build Android real: android.jar/SDK não localizado.

## Atenção / limitações atuais
- GameData.external(), setExternal() e fromTreeUri() são apenas scaffolding; fluxo SAF ainda não está ligado ao launcher.
- Launcher ainda importa/copía arquivos para getFilesDir(); seleção de pasta externa não concluída.
- GameData.check() valida BFS por tamanho, não por hash.
- O portmaster v2.3.0 é referência de gerador/patches; fo2.aarch64 é Linux/glibc, não usar no Android.
- fo2_zoom.dll usa stub ZOOM_Init; steam_api.dll e dxwrapper.dll não são necessários.
- Runtime atual pcrecomp: commit 35548b8d; 14 patches nos endereços do EXE antigo.
- Não adaptar os 14 patches antes do primeiro boot do jogo Zoom.

## Próxima etapa (aguardar aprovação)
1. Instalar em fo2-work\tools, de fontes oficiais e verificando versão/hash: Zig, pcrecomp no commit 35548b8d/licença, Android NDK e apksigner.
2. Antes de instalar, conferir versões disponíveis e espaço livre; não instalar no sistema.
3. Adaptar gerador para EXE Zoom usando referência portmaster; executar catalog.ps1 e resumir resultado.

## Regras
- Preservar projeto original, branch/commits, alterações não commitadas, jogo e recovery.
- Não enviar .so, .o, .apk, .bfs, C gerado ou arquivos do jogo ao GitHub.
- Repositório deve permanecer privado; antes do primeiro push, mostrar conteúdo e pedir confirmação.
- Não pedir/salvar credenciais; usuário faz gh auth login.
- Uma mudança por vez; compilar/testar após cada mudança.
- Não apagar arquivos por falta de espaço sem listar itens/tamanhos e receber confirmação.
- HANDOFF máximo 80 linhas; atualizar e commitar ao fim de cada etapa.
