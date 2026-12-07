# FlatOut 2 Android Zoom — versão experimental

Este branch contém o código-fonte público do projeto **FlatOut 2 Android Zoom**, direcionado a dispositivos Android ARM64.

- **Pacote:** `flatout.com`
- **Versão do APK:** `0.7.35-zoom`
- **ABI:** `arm64-v8a`
- **Android mínimo:** 10 (API 29)
- **Target SDK:** 35

## Download

O APK assinado e o arquivo SHA-256 estão nos [GitHub Releases](https://github.com/v39192503-ux/flatout2-portmaster/releases).

## Requisitos do jogo

O APK **não inclui os arquivos proprietários do FlatOut 2**. Para utilizar o port, o usuário precisa fornecer uma cópia legítima e compatível do jogo **Zoom Platform**, com os arquivos originais exigidos pelo launcher. Não distribua executáveis, arquivos BFS, DLLs ou dados do jogo neste repositório.

## Código-fonte

O projeto Android está em `android-prototype/`. O código Java, recursos Android, manifestos, documentação e ferramentas de validação permitidas estão versionados neste branch.

Arquivos proprietários do jogo, chaves de assinatura, APKs, bibliotecas/objetos compilados e artefatos nativos derivados não fazem parte do código-fonte publicado. Por isso, o checkout público documenta e disponibiliza o código permitido, mas não representa por si só um ambiente completo e reproduzível para reconstruir todos os componentes nativos do APK.

O workflow do GitHub Actions valida os arquivos-fonte do launcher, os recursos XML e a compilação Java. Ele **não** compila o motor nativo completo, não empacota nem assina o APK.

## Estado de testes

A versão 0.7.35-zoom foi compilada, alinhada e teve a assinatura Android verificada. **Instalação em dispositivo, inicialização do jogo, corrida, áudio, controles e desempenho ainda não foram validados**; não interprete a verificação do APK como prova de jogabilidade funcional.

## Licença e créditos

Este projeto deriva do port público [badcats72/flatout2-portmaster](https://github.com/badcats72/flatout2-portmaster). Consulte os arquivos de licença e avisos de terceiros incluídos no repositório. FlatOut 2 e suas marcas pertencem aos respectivos titulares. Este projeto comunitário não é afiliado nem endossado pelos titulares dos direitos.
