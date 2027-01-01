"""Analisa um canal do YouTube com o yt-dlp, sem chave de API.

Uso: python analisar.py LINK_DO_CANAL [--aba shorts|videos] [--top 20] [--limite N] [--pasta analises]
"""
import argparse
import csv
import importlib.util
import json
import re
import shutil
import statistics
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

SEM_VIEWS = 60  # quantos vídeos abrir um a um quando a lista do canal vem sem visualizações

CREDITO = re.compile(r"(?<!\w)(?:cr[eé]dit\w*|cr[eé]ditos? a|v[ií]a|cortes[ií]a|fonte|fuente|source|original|cr\.?|by|por|📷|🎥|📹)"
                     r"\s*(?:de|do|da|to|by|video|v[ií]deo)?\s*[:：\-]?\s*@([\w.]{2,40})", re.I)


def ytdlp(*args):
    if importlib.util.find_spec("yt_dlp"):
        base = [sys.executable, "-m", "yt_dlp"]
    elif shutil.which("yt-dlp"):
        base = ["yt-dlp"]
    else:
        sys.exit('Falta o yt-dlp: python -m pip install -U "yt-dlp[default]"')
    if not shutil.which("deno") and shutil.which("node"):
        base += ["--js-runtimes", "node"]
    return subprocess.run(base + ["--no-warnings", "--encoding", "utf-8", *args],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")


def endereco(link, aba):
    """Aceita @nome, link do canal ou link de uma aba do canal e devolve o link da aba pedida."""
    if link.startswith("@"):
        link = "https://www.youtube.com/" + link
    m = re.match(r"https?://(?:www\.|m\.)?youtube\.com/(@[^/?#]+|(?:channel|c|user)/[^/?#]+)", link)
    if not m:
        sys.exit("Isso não parece o link de um canal. Exemplo: https://www.youtube.com/@nome")
    return f"https://www.youtube.com/{m.group(1)}/{aba}"


def creditos(texto, canal=""):
    achados = {x.rstrip(".") for x in CREDITO.findall(texto or "")}
    return sorted(x for x in achados if x.lower() != canal.lstrip("@").lower())


def milhar(n):
    return "?" if n is None else f"{n:,}".replace(",", ".")


def celula(t):
    return re.sub(r"\s+", " ", str(t or "")).replace("|", "/").replace("[", "(").replace("]", ")")


def detalhes(ids):
    def parte(lote):
        return ytdlp("--ignore-errors", "--skip-download", "--print",
                     "%(.{id,duration,upload_date,description,view_count,like_count,comment_count,channel_follower_count})j",
                     *[f"https://www.youtube.com/watch?v={i}" for i in lote]).stdout

    saida = {}
    with ThreadPoolExecutor(3) as grupo:
        for texto in grupo.map(parte, [x for x in (ids[i::3] for i in range(3)) if x]):
            for linha in texto.splitlines():
                if linha.startswith("{"):
                    d = json.loads(linha)
                    saida[d["id"]] = d
    return saida


def relatorio(info, videos, top, det, recentes, aba, limite):
    canal = info.get("channel") or info.get("title") or "canal"
    com_views = [v for v in videos if v.get("view_count") is not None]
    mediana = statistics.median(v["view_count"] for v in com_views) if com_views else 0
    recorte = f"os {len(videos)} mais recentes (recorte)" if limite and len(videos) >= limite else f"{len(videos)}, a aba inteira"
    out = [f"# Análise de {canal}", "", f"Feita em {date.today():%d/%m/%Y}. Aba {aba}: {recorte}.", "", "## Números", "",
           f"- Inscritos: {milhar(info.get('channel_follower_count'))}",
           f"- Mediana de visualizações: {milhar(int(mediana))} (metade dos vídeos fica abaixo disso)"]
    if com_views:
        total = sum(v["view_count"] for v in com_views)
        dez = sorted((v["view_count"] for v in com_views), reverse=True)[:max(1, len(com_views) // 10)]
        if total:
            out.append(f"- Os 10% mais vistos somam {100 * sum(dez) / total:.0f}% das visualizações")
    datas = sorted({det[v["id"]]["upload_date"] for v in recentes if det.get(v["id"], {}).get("upload_date")})
    todas = [det[v["id"]]["upload_date"] for v in recentes if det.get(v["id"], {}).get("upload_date")]
    if len(todas) > 1:
        dias = (datetime.strptime(datas[-1], "%Y%m%d") - datetime.strptime(datas[0], "%Y%m%d")).days
        out.append(f"- Ritmo: os {len(todas)} mais recentes saíram em {dias + 1} dia(s); o último em "
                   f"{datetime.strptime(datas[-1], '%Y%m%d'):%d/%m/%Y}")
    duracoes = [det[v["id"]]["duration"] for v in top if det.get(v["id"], {}).get("duration")]
    if duracoes:
        out.append(f"- Duração dos mais vistos: de {min(duracoes):.0f} a {max(duracoes):.0f} s, mediana {statistics.median(duracoes):.0f} s")
    tags = Counter(t.lower() for v in top for t in set(re.findall(r"#\w+", f"{v.get('title')} {det.get(v['id'], {}).get('description') or ''}")))
    if tags:
        out.append("- Hashtags dos mais vistos: " + ", ".join(f"{t} ({n})" for t, n in tags.most_common(8)))
    falhas = [v for v in top if v["id"] not in det]
    if falhas:
        out.append(f"- Sem detalhes de {len(falhas)} dos mais vistos (o YouTube não respondeu): duração, data e crédito ficaram em branco")
    out += ["", f"## Os {len(top)} mais vistos", "", "| # | Vídeo | Views | x mediana | Duração | Data | Crédito na descrição |",
            "|---|---|---|---|---|---|---|"]
    for n, v in enumerate(top, 1):
        d = det.get(v["id"], {})
        dia = d.get("upload_date")
        vezes = f"{v['view_count'] / mediana:.1f}" if mediana else "?"
        cred = ", ".join("@" + c for c in creditos(d.get("description"), info.get("uploader_id") or "")) or "-"
        out.append(f"| {n} | [{celula(v.get('title'))}](https://www.youtube.com/watch?v={v['id']}) | {milhar(v['view_count'])} | {vezes} "
                   f"| {str(round(d['duration'])) + ' s' if d.get('duration') else '?'} "
                   f"| {f'{dia[6:]}/{dia[4:6]}/{dia[:4]}' if dia else '?'} | {cred} |")
    return "\n".join(out) + "\n"


def main():
    p = argparse.ArgumentParser(description="Analisa um canal do YouTube.")
    p.add_argument("canal", help="link do canal ou @nome")
    p.add_argument("--aba", choices=["shorts", "videos"], default="shorts")
    p.add_argument("--top", type=int, default=20, help="quantos dos mais vistos detalhar (padrão: 20)")
    p.add_argument("--limite", type=int, help="olhar só os N mais recentes (padrão: todos)")
    p.add_argument("--pasta", default="analises", help="onde salvar (padrão: analises na pasta atual)")
    a = p.parse_args()
    url = endereco(a.canal, a.aba)
    print(f"Lendo {url} ...", flush=True)
    r = ytdlp("--flat-playlist", "-J", *(["--playlist-end", str(a.limite)] if a.limite else []), "--", url)
    try:
        info = json.loads(r.stdout)
    except json.JSONDecodeError:
        info = None
    videos = [v for v in (info or {}).get("entries") or [] if v and v.get("id")]
    if not videos:
        erro = [x for x in r.stderr.splitlines() if "ERROR" in x]
        sys.exit("FALHOU  " + (erro or [f"nenhum vídeo na aba {a.aba}; tente a outra aba"])[-1][:300])
    det = {}
    if all(v.get("view_count") is None for v in videos):
        # O YouTube às vezes muda a página e a lista vem sem visualizações: pega de cada vídeo.
        if len(videos) > SEM_VIEWS and not a.limite:
            print(f"A lista tem {len(videos)} vídeos, mas veio sem visualizações: vou olhar só os {SEM_VIEWS} mais recentes (use --limite para mudar).")
            a.limite = SEM_VIEWS
            videos = videos[:SEM_VIEWS]
        print(f"Lendo as visualizações de {len(videos)} vídeos, um a um (pode levar alguns minutos) ...", flush=True)
        det = detalhes([v["id"] for v in videos])
        for v in videos:
            v["view_count"] = det.get(v["id"], {}).get("view_count")
        if all(v["view_count"] is None for v in videos):
            sys.exit("FALHOU  o YouTube não entregou as visualizações. Atualize o yt-dlp ou tente mais tarde.")
    top = sorted((v for v in videos if v.get("view_count") is not None), key=lambda v: -v["view_count"])[:a.top]
    recentes = videos[:10]
    ids = [i for i in dict.fromkeys(v["id"] for v in top + recentes) if i not in det]
    if ids:
        print(f"{len(videos)} vídeos. Pegando detalhes de {len(ids)} (uns segundos cada) ...", flush=True)
        det.update(detalhes(ids))
    if info.get("channel_follower_count") is None:
        info["channel_follower_count"] = next((d["channel_follower_count"] for d in det.values() if d.get("channel_follower_count")), None)
    nome = re.sub(r"[^\w.-]", "", (info.get("uploader_id") or info.get("channel") or info.get("id") or "canal").lstrip("@")) or "canal"
    pasta = Path(a.pasta).expanduser().resolve() / nome
    pasta.mkdir(parents=True, exist_ok=True)
    with open(pasta / "videos.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["título", "link", "visualizações"])
        w.writerows([v.get("title"), f"https://www.youtube.com/watch?v={v['id']}", v.get("view_count")] for v in videos)
    (pasta / "analise.md").write_text(relatorio(info, videos, top, det, recentes, a.aba, a.limite), encoding="utf-8")
    print(f"OK      {pasta / 'analise.md'}")


if __name__ == "__main__":
    main()
