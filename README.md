# Skills de Shorts para o Claude Code

Skills em português para quem faz Shorts com o Claude Code no computador.

| Skill | O que faz | |
|---|---|---|
| `/baixar-video` | Baixa o vídeo, ou só o áudio, de um link do YouTube, TikTok, Instagram, X e outros, e anota a origem | principal |
| `/analisar-canal` | Lista os vídeos de um canal do YouTube e mostra os mais vistos, o que passou da média, o ritmo e os créditos | opcional |
| `/achar-fonte` | Procura de onde veio um clipe repostado: a versão completa, sem texto nem tarja, e confere comparando os quadros | opcional |

## Instalar

Só funciona no **Claude Code do computador** (aba Code do aplicativo, ou terminal). Não serve o chat do site nem o celular.

1. Nesta página, clique em **Code** e depois em **Download ZIP**. Deixe o arquivo na pasta Downloads.
2. Abra o Claude Code e escreva:

   > Extrai o shorts-skills-main.zip que está na minha pasta Downloads, lê o INSTALAR.md e instala pra mim.

3. Ele mostra o que falta, pergunta se você quer a parte opcional e pede sua permissão.
4. No fim, feche e abra o Claude.

Para instalar à mão, com Python, ffmpeg e yt-dlp já no computador: `python instalar.py`, ou `python instalar.py --opcional` para levar tudo.

## Usar

```
/baixar-video LINK
/analisar-canal https://www.youtube.com/@canal
/achar-fonte LINK-DO-SHORT
```

Dá para juntar: "analisa esse canal e acha a fonte dos 5 mais vistos".

## O que esperar do achador de fonte

- Ele não acha sempre. Clipe muito repostado às vezes só existe com texto por cima, e aí ele avisa.
- "Mesmo clipe" quer dizer que os quadros batem. Não prova quem gravou.
- Texto e logo quem confere é o Claude, olhando os quadros. Dê uma olhada também.
- A busca por imagem (Google Lens, Yandex) funciona melhor com a extensão Claude no Chrome. Sem ela, o Claude pede para você abrir os links.

## Avisos

- Baixar ou achar a fonte **não dá direito de repostar**. Peça permissão ao dono ou use vídeo com licença livre.
- Vídeo privado ou que pede login não baixa. Nada aqui usa senha, cookie ou chave.
- Parou de funcionar? Atualize: `python -m pip install -U "yt-dlp[default]"`

Estas skills usam [yt-dlp](https://github.com/yt-dlp/yt-dlp), [FFmpeg](https://ffmpeg.org) e [OpenCV](https://opencv.org), que são instalados à parte.
