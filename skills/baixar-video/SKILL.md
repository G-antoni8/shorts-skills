---
name: baixar-video
description: "Baixa vídeo (ou só o áudio em mp3) de um link do YouTube, TikTok, Instagram, X e outros sites, usando o yt-dlp, e anota a origem. Use em /baixar-video, ou quando a pessoa mandar um link e pedir para baixar o vídeo ou o áudio."
---

# baixar-video

O programa é o `baixar.py`, que fica na mesma pasta deste SKILL.md. Use o caminho completo dele nos comandos.

1. Na primeira vez, conferir os programas: `python "<pasta desta skill>/baixar.py" --checar`
   - Se faltar algo, mostrar à pessoa os comandos de instalação (Windows: `winget install Gyan.FFmpeg`, `winget install DenoLand.Deno` e `python -m pip install -U "yt-dlp[default]"`; Mac: `brew install ffmpeg deno yt-dlp`) e só instalar com o ok dela.
   - No Mac e no Linux o comando costuma ser `python3`.
2. Baixar: `python "<pasta desta skill>/baixar.py" "LINK" --nome nome-curto`
   - Vários links: todos na mesma linha. Só áudio: `--audio`. Arquivo menor: `--max 1280`.
   - Salva em `videos-baixados`, na pasta aberta. Para outro lugar: `--pasta "CAMINHO"`.
   - A origem de cada vídeo fica em `FONTES.csv`, na mesma pasta.
3. Conferir que saiu `OK` e dizer onde o arquivo ficou.

## Regras
- Baixar só os links que a pessoa pediu.
- Vídeo dos outros tem dono: não repostar nem usar em publicação sem permissão ou licença. Avisar se a pessoa quiser fazer isso.
- Se o site pedir login ou o vídeo for privado, parar e avisar. Não usar cookies nem senha.
- Se um site que funcionava parar de funcionar, o yt-dlp pode estar velho. Propor a atualização: `python -m pip install -U "yt-dlp[default]"`.
