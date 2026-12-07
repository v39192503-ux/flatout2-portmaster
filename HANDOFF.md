# Notas públicas de desenvolvimento — FlatOut 2 Android / Zoom

Este documento resume o escopo técnico compartilhável do branch Android Zoom. Não contém caminhos de máquinas de desenvolvimento, credenciais, chaves de assinatura ou arquivos do jogo.

## Escopo

- Alvo: Android ARM64, pacote `flatout.com`.
- Build identificado como Zoom Platform, versão do aplicativo `0.7.35-zoom`.
- Dados do jogo são fornecidos pelo próprio usuário e não são distribuídos aqui.
- O código Android e as ferramentas/documentação permitidas ficam em `android-prototype/` e `tools/`.

## Proteção de conteúdo

Não publicar neste repositório nem em GitHub Actions:
- executável do jogo, DLLs proprietárias ou arquivos BFS;
- dados de jogo, saves ou conteúdo extraído;
- chaves/keystores, senhas ou arquivos DPAPI;
- APKs, bibliotecas nativas compiladas, objetos ou código nativo derivado protegido.

A validação de CI verifica a árvore versionada contra extensões e diretórios de build proibidos.

## Build e validação

O workflow `.github/workflows/android-launcher-check.yml` valida os arquivos Android XML, compila recursos com AAPT2 e verifica as fontes Java com JDK 17 e Android API 35. Ele não compila o motor nativo completo, não assina nem publica APKs.

## Estado da versão 0.7.35-zoom

O APK foi alinhado e assinado; a verificação criptográfica da assinatura foi aprovada. Instalação em aparelho e testes reais de menu, corrida, áudio, controles, salvamento, retomada e desempenho permanecem pendentes. Nenhuma dessas funcionalidades deve ser considerada validada apenas pela compilação.
