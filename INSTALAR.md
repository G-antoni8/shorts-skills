# Instalar as skills de Shorts (passos para o Claude)

A pessoa pediu para instalar estas skills no computador dela. Responda em português, com passos curtos; ela pode ser iniciante.

Isto só funciona no Claude Code rodando no computador da pessoa (aplicativo na aba Code, ou terminal). Se você estiver no chat do site, no celular ou em uma sessão na nuvem, pare e explique isso.

## 1. Ver o que falta (não instala nada)

Leia os `SKILL.md` e os `.py` de `skills/` e `opcional/`. Depois confira Python (3.9 ou mais novo), ffmpeg, deno ou node, e yt-dlp:

- Windows: `python --version`. Se abrir a Microsoft Store ou der erro, o Python não está instalado.
- Mac/Linux: `python3 --version`.
- Com o Python funcionando: `python skills/baixar-video/baixar.py --checar` mostra o resto.

## 2. Pedir o ok

Pergunte se a pessoa quer também a parte opcional: `analisar-canal` (analisa um canal do YouTube) e `achar-fonte` (acha a versão limpa de um clipe repostado). A `achar-fonte` precisa de mais um programa, o OpenCV.

Mostre a lista só do que falta e pergunte se pode instalar. Espere o sim. Não instale o que já existe.

## 3. Instalar só o que falta

Windows (PowerShell):

```powershell
winget install --id Python.Python.3.12 -e --accept-package-agreements --accept-source-agreements
winget install --id Gyan.FFmpeg -e --accept-package-agreements --accept-source-agreements
winget install --id DenoLand.Deno -e --accept-package-agreements --accept-source-agreements
```

O terminal aberto não enxerga programas recém-instalados. Antes de usar, atualize o PATH **no mesmo comando** (cada comando novo pode precisar disso até reabrir o aplicativo):

```powershell
$env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')
python -m pip install -U "yt-dlp[default]"
```

Mac com Homebrew: `brew install python ffmpeg deno yt-dlp`. Sem Homebrew, mostre https://brew.sh e deixe a pessoa instalar.

Linux: `ffmpeg` pelo gerenciador do sistema e `yt-dlp` por `pipx install "yt-dlp[default]"`.

Se aparecer pedido de senha ou janela de permissão do sistema, quem responde é a pessoa.

Só se ela quis a parte opcional, no mesmo Python: `python -m pip install opencv-python-headless`. Se o sistema recusar o `pip` (comum no Mac e no Linux), crie um ambiente com `python3 -m venv ~/.shorts-venv`, instale nele `"yt-dlp[default]" opencv-python-headless` e use o Python dele para rodar as skills.

## 4. Copiar as skills

Na pasta deste repositório: `python instalar.py`, ou `python instalar.py --opcional` para levar a parte opcional. Ele copia para `~/.claude/skills/`. Se disser `JÁ EXISTE`, pergunte antes de usar `--atualizar`, que substitui.

## 5. Testar

1. `python "<skills>/baixar-video/baixar.py" --checar` precisa mostrar `OK` em yt-dlp e ffmpeg.
2. Com a parte opcional: `python "<skills>/achar-fonte/fonte.py" checar` precisa mostrar `OK` em tudo.
3. Peça à pessoa um link curto e baixe com `--pasta` apontando para a pasta Downloads dela. Precisa sair `OK`.

## 6. Avisar

Diga o que foi instalado e onde. Peça para fechar e abrir o aplicativo do Claude por completo, e então, em uma conversa nova, escrever `/baixar-video` seguido do link. Se instalou a parte opcional, apresente também `/analisar-canal` e `/achar-fonte`.
