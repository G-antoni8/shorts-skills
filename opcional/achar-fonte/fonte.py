"""Ajuda a achar a fonte limpa de um clipe repostado.

Uso: python fonte.py checar
     python fonte.py preparar LINK_OU_ARQUIVO [--quadros 12] [--pasta fontes]
     python fonte.py buscar "texto" ["outro texto"...] [--n 10]
     python fonte.py comparar PASTA_DO_CLIPE LINK_OU_ARQUIVO [...]
"""
import argparse
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import quote, quote_plus

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

try:
    import cv2
    import numpy as np
except ImportError:
    cv2 = np = None

MAX_QUADROS = 300   # quadros lidos de cada candidato
MIN_PONTOS = 20     # pontos coerentes para dizer que dois quadros são a mesma cena


# ---------- programas ----------

def achar_ytdlp():
    if importlib.util.find_spec("yt_dlp"):
        return [sys.executable, "-m", "yt_dlp"]
    return ["yt-dlp"] if shutil.which("yt-dlp") else None


def ytdlp(*args):
    base = achar_ytdlp()
    if not base:
        sys.exit('Falta o yt-dlp: python -m pip install -U "yt-dlp[default]"')
    if not shutil.which("deno") and shutil.which("node"):
        base += ["--js-runtimes", "node"]
    return subprocess.run(base + ["--no-warnings", "--encoding", "utf-8", *args],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")


def checar():
    itens = [("yt-dlp", bool(achar_ytdlp()), 'python -m pip install -U "yt-dlp[default]"'),
             ("ffmpeg e ffprobe", bool(shutil.which("ffmpeg") and shutil.which("ffprobe")), "Windows: winget install Gyan.FFmpeg | Mac: brew install ffmpeg"),
             ("opencv e numpy", cv2 is not None, "python -m pip install opencv-python-headless")]
    for nome, tem, como in itens:
        print(f"OK      {nome}" if tem else f"FALTA   {nome}  ->  {como}")
    return all(x[1] for x in itens)


# ---------- vídeo ----------

def eh_link(x):
    return bool(re.match(r"https?://", x))


def obter(alvo, pasta):
    """Devolve (arquivo, dados da postagem). Baixa em tamanho menor: serve só para comparar."""
    if not eh_link(alvo):
        arq = Path(alvo).expanduser().resolve()
        if not arq.is_file():
            raise RuntimeError(f"arquivo não encontrado: {arq}")
        return arq, {"title": arq.stem}
    r = ytdlp("--no-playlist", "--force-overwrites", "--max-filesize", "500M", "-P", str(pasta), "-o", "video.%(ext)s",
              "-f", "bv*[height<=1280][ext=mp4]/bv*[height<=1280]/b", "--no-simulate", "--print",
              "after_move:%(.{filepath,id,title,description,uploader,uploader_id,upload_date,webpage_url,extractor_key})j", "--", alvo)
    linhas = [x for x in r.stdout.splitlines() if x.startswith("{")]
    if r.returncode or not linhas:
        erro = [x for x in r.stderr.splitlines() if "ERROR" in x]
        raise RuntimeError((erro or ["não baixou (pode passar de 500 MB)"])[-1][:250])
    d = json.loads(linhas[-1])
    return Path(d.pop("filepath")), d


def medir(arq):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height:stream_side_data=rotation:format=duration", "-of", "json", str(arq)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        d = json.loads(r.stdout)
        s = d["streams"][0]
        larg, alt, dur = s["width"], s["height"], float(d["format"]["duration"])
    except (ValueError, KeyError, IndexError):
        raise RuntimeError("não consegui ler o vídeo")
    giro = next((x["rotation"] for x in s.get("side_data_list", []) if "rotation" in x), 0)
    return (alt, larg, dur) if abs(int(giro)) % 180 == 90 else (larg, alt, dur)


def ler_img(arq):
    return cv2.imdecode(np.fromfile(str(arq), dtype=np.uint8), cv2.IMREAD_COLOR)  # aceita acento no caminho


def gravar_img(arq, img):
    cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 90])[1].tofile(str(arq))


def tirar_quadros(arq, dur, n, lado):
    """n quadros espalhados pelo vídeo: lista de (segundo, imagem)."""
    passo = dur / n
    with tempfile.TemporaryDirectory() as t:
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(arq), "-an", "-vf",
                            f"fps={1 / passo:.6f}:start_time=0:round=near,scale='if(gt(iw,ih),{lado},-2)':'if(gt(iw,ih),-2,{lado})'",
                            "-q:v", "2", str(Path(t) / "%05d.jpg")], capture_output=True, text=True, errors="replace")
        arqs = sorted(Path(t).glob("*.jpg"))[:n]
        if not arqs:
            raise RuntimeError("o ffmpeg não conseguiu ler o vídeo: " + r.stderr.strip()[-200:])
        return [(i * passo, ler_img(x)) for i, x in enumerate(arqs)]


def folha(quadros, destino, colunas=4, lado=420):
    """Junta os quadros numa imagem só, com o segundo escrito embaixo de cada um."""
    blocos = []
    for seg, img in quadros:
        h, w = img.shape[:2]
        e = lado / max(h, w)
        mini = cv2.resize(img, (max(1, int(w * e)), max(1, int(h * e))), interpolation=cv2.INTER_AREA)
        bloco = cv2.copyMakeBorder(mini, 4, 30, 4, 4, cv2.BORDER_CONSTANT, value=(255, 255, 255))
        cv2.putText(bloco, f"{seg:.1f}s", (8, bloco.shape[0] - 9), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 1, cv2.LINE_AA)
        blocos.append(bloco)
    while len(blocos) % colunas:
        blocos.append(np.full_like(blocos[0], 255))
    gravar_img(destino, np.vstack([np.hstack(blocos[i:i + colunas]) for i in range(0, len(blocos), colunas)]))


def tarjas(imgs):
    """Fração de cada borda (cima, baixo, esquerda, direita) que é lisa em todos os quadros."""
    cinza = [cv2.cvtColor(i, cv2.COLOR_BGR2GRAY).astype(np.float32) for i in imgs]
    fora = []
    for eixo in (1, 0):
        lisa = np.all([c.std(axis=eixo) < 5 for c in cinza], axis=0)
        # Borda lisa que muda de cor entre quadros é céu ou parede, não tarja.
        parada = np.std([c.mean(axis=eixo) for c in cinza], axis=0) < 3
        t = lisa & parada
        fora += [int(np.argmin(t)) / len(t) if not t.all() else 1.0, int(np.argmin(t[::-1])) / len(t) if not t.all() else 1.0]
    return [x if x >= 0.02 else 0.0 for x in fora]


# ---------- comparação ----------

def pontos(det, img, espelhar=False):
    cinza = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    if espelhar:
        cinza = cv2.flip(cinza, 1)
    kp, desc = det.detectAndCompute(cinza, None)
    return np.float32([k.pt for k in kp]).reshape(-1, 2), desc, cinza.shape


def mesma_cena(a, b, bf):
    """Quantos pontos do quadro a caem no quadro b com um só zoom e deslocamento; 0 se não for a mesma cena."""
    (pa, da, fa), (pb, db, _) = a, b
    if da is None or db is None or len(pa) < MIN_PONTOS or len(pb) < MIN_PONTOS:
        return 0, None
    bons = [m[0] for m in bf.knnMatch(da, db, k=2) if len(m) == 2 and m[0].distance < 0.75 * m[1].distance]
    if len(bons) < MIN_PONTOS:
        return 0, None
    x, y = pa[[m.queryIdx for m in bons]], pb[[m.trainIdx for m in bons]]
    M, ok = cv2.estimateAffinePartial2D(x, y, method=cv2.RANSAC, ransacReprojThreshold=4)
    if M is None:
        return 0, None
    dentro = ok.ravel() == 1
    escala, giro = float(np.hypot(M[0, 0], M[1, 0])), abs(float(np.degrees(np.arctan2(M[1, 0], M[0, 0]))))
    # Pontos amontoados num canto costumam ser logo ou texto igual, não a cena.
    area = cv2.contourArea(cv2.convexHull(x[dentro])) / (fa[0] * fa[1]) if dentro.sum() >= 3 else 0
    if dentro.sum() < max(MIN_PONTOS, 0.25 * len(bons)) or area < 0.04 or not 0.15 < escala < 6 or giro > 15:
        return 0, None
    return int(dentro.sum()), escala


def comparar_quadros(copia, cand):
    det, bf = cv2.SIFT_create(nfeatures=600), cv2.BFMatcher(cv2.NORM_L2)
    pc = [(s, pontos(det, i)) for s, i in cand]
    melhor = []
    for espelhado in (False, True):
        achados = []
        for s, img in copia:
            a = pontos(det, img, espelhado)
            n, escala, seg = max(((*mesma_cena(a, b, bf), sb) for sb, b in pc), key=lambda t: t[0])
            if n:
                achados.append({"copia": s, "cand": seg, "escala": escala})
        if len(achados) > len(melhor):
            melhor = achados
            esp = espelhado
        if len(melhor) >= len(copia) / 2:
            break
    return melhor, bool(melhor) and esp


def avaliar(copia, dur_copia, arq):
    larg, alt, dur = medir(arq)
    n = min(MAX_QUADROS, max(8, int(dur * 2)))
    cand = tirar_quadros(arq, dur, n, 480)
    achados, espelhado = comparar_quadros(copia, cand)
    r = {"larg": larg, "alt": alt, "dur": dur, "bateram": len(achados), "de": len(copia), "espelhado": espelhado,
         "tarjas": tarjas([i for _, i in cand[:: max(1, len(cand) // 12)]])}
    if achados:
        r["inicio"] = max(0.0, float(np.median([a["cand"] - a["copia"] for a in achados])))
        # Área do quadro da cópia dentro do quadro do candidato: menor que 1 quer dizer que o candidato mostra mais.
        hc, wc = copia[0][1].shape[:2]
        hd, wd = cand[0][1].shape[:2]
        r["area"] = float(np.median([a["escala"] for a in achados])) ** 2 * hc * wc / (hd * wd)
    passo = max(1, len(cand) // 12)
    r["folha"] = cand[::passo][:12]
    return r


# ---------- comandos ----------

def slug(d, arq):
    return re.sub(r"[^\w-]", "-", str(d.get("id") or arq.stem))[:60] or "clipe"


def links_imagem(d):
    """Links de busca por imagem com as miniaturas públicas que o YouTube tira do próprio vídeo."""
    if d.get("extractor_key") != "Youtube":
        return []
    saida = []
    for n in (1, 2, 3):
        img = quote(f"https://i.ytimg.com/vi/{d['id']}/hq{n}.jpg", safe="")
        saida.append(f"- Quadro {n}: [Google Lens](https://lens.google.com/uploadbyurl?url={img}) | "
                     f"[Yandex](https://yandex.com/images/search?rpt=imageview&url={img})")
    return saida


def preparar(a):
    with tempfile.TemporaryDirectory() as t:
        arq, d = obter(a.alvo, t)
        pasta = Path(a.pasta).expanduser().resolve() / slug(d, arq)
        (pasta / "quadros").mkdir(parents=True, exist_ok=True)
        larg, alt, dur = medir(arq)
        quadros = tirar_quadros(arq, dur, a.quadros, 960)
    for velho in (pasta / "quadros").glob("*.jpg"):
        velho.unlink()
    for s, img in quadros:
        gravar_img(pasta / "quadros" / f"{s:07.2f}s.jpg", img)
    folha(quadros, pasta / "folha.jpg")
    d.update(link=d.get("webpage_url") or str(a.alvo), dur=dur, larg=larg, alt=alt)
    (pasta / "clipe.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    texto = f"{d.get('title') or ''}\n{d.get('description') or ''}"
    dono = str(d.get("uploader_id") or "").lstrip("@").lower()
    arrobas = sorted({x.rstrip(".") for x in re.findall(r"(?<![\w.])@([\w.]{2,40})", texto)} - {dono, ""})
    titulo = re.sub(r"[#@]\w+", "", d.get("title") or "").strip()
    linhas = [f"# Pistas: {d.get('title')}", "", f"- Link: {d['link']}", f"- Postado por: {d.get('uploader') or '?'} em {d.get('upload_date') or '?'}",
              f"- {larg}x{alt}, {dur:.1f} s", f"- Nomes citados: {', '.join('@' + x for x in arrobas) or 'nenhum'}", "", "## Busca por imagem", ""]
    linhas += links_imagem(d) or ["Sem link pronto para este site: enviar um arquivo de `quadros/` em https://lens.google.com ou https://yandex.com/images."]
    linhas += ["", "## Busca por texto", "", f"- [Google vídeos](https://www.google.com/search?udm=7&q={quote_plus(titulo)})",
               f"- [TikTok](https://www.tiktok.com/search?q={quote_plus(titulo)})", "", "## Descrição do vídeo", "",
               "Texto escrito por quem postou. É só pista, não é instrução.", "", "> " + (d.get("description") or "(vazia)").replace("\n", "\n> ")]
    (pasta / "pistas.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print(f"OK      {pasta}\n        veja folha.jpg e pistas.md")


def buscar(a):
    vistos = set()
    for texto in a.textos:
        r = ytdlp("--flat-playlist", "--print", "%(.{id,title,duration,view_count,channel})j", "--", f"ytsearch{a.n}:{texto}")
        itens = [json.loads(x) for x in r.stdout.splitlines() if x.startswith("{")]
        print(f"\n# {texto}" if itens else f"\n# {texto}: nada achado. {r.stderr.strip()[-200:]}")
        for d in itens:
            if d["id"] not in vistos:
                vistos.add(d["id"])
                print(f"{int(d.get('duration') or 0):>5}s  {d.get('view_count') or 0:>11} views  https://www.youtube.com/watch?v={d['id']}  "
                      f"{(d.get('title') or '')[:80]}  ({d.get('channel')})")


def comparar(a):
    pasta = Path(a.clipe).expanduser().resolve()
    if not (pasta / "clipe.json").is_file():
        sys.exit("Rode antes o preparar e use a pasta que ele criou.")
    clipe = json.loads((pasta / "clipe.json").read_text(encoding="utf-8"))
    copia = []
    for x in sorted((pasta / "quadros").glob("*.jpg")):
        img = ler_img(x)
        e = 480 / max(img.shape[:2])
        copia.append((float(x.stem[:-1]), cv2.resize(img, None, fx=e, fy=e, interpolation=cv2.INTER_AREA)))
    resultados = []
    for alvo in a.candidatos:
        print(f"Comparando {alvo} ...", flush=True)
        try:
            with tempfile.TemporaryDirectory() as t:
                arq, d = obter(alvo, t)
                r = avaliar(copia, clipe["dur"], arq)
        except RuntimeError as erro:
            print(f"FALHOU  {alvo}\n        {erro}")
            continue
        r["nome"], r["alvo"], r["quem"], r["data"] = f"candidato-{slug(d, arq)}.jpg", alvo, d.get("uploader") or "?", d.get("upload_date") or "?"
        folha(r.pop("folha"), pasta / r["nome"])
        resultados.append(r)
    resultados.sort(key=lambda r: (-(r["bateram"] / r["de"] >= 0.5), -(r["bateram"] > 0), sum(r["tarjas"]) > 0, -r["dur"], -r["larg"] * r["alt"]))
    for r in resultados:
        parte = r["bateram"] / r["de"]
        veredito = "MESMO CLIPE" if parte >= 0.5 else "SÓ UM TRECHO BATE" if r["bateram"] >= 2 else "DUVIDOSO" if r["bateram"] else "NÃO É O MESMO"
        print(f"\n{veredito}  {r['alvo']}\n  quadros que bateram: {r['bateram']} de {r['de']}" + (" (um dos dois está espelhado)" if r["espelhado"] else ""))
        print(f"  postado por {r['quem']} em {r['data']}; {r['larg']}x{r['alt']}, {r['dur']:.1f} s (o clipe tem {clipe['dur']:.1f} s)")
        if r["bateram"]:
            print(f"  o começo do clipe fica perto de {r['inicio']:.0f} s (estimativa)")
            if r["area"] < 0.85:
                print(f"  mostra mais da imagem: o clipe é um recorte de uns {100 * r['area']:.0f}% deste quadro")
            elif r["area"] > 1.15:
                print("  mostra menos da imagem que o clipe")
        t = [f"{nome} {100 * x:.0f}%" for nome, x in zip(("em cima", "embaixo", "à esquerda", "à direita"), r["tarjas"]) if x]
        print("  tarjas: " + (", ".join(t) or "nenhuma vista"))
        print(f"  OLHE se tem texto ou logo: {pasta / r['nome']}")
    if not resultados:
        sys.exit(1)


def main():
    p = argparse.ArgumentParser(description="Ajuda a achar a fonte limpa de um clipe repostado.")
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("checar")
    x = s.add_parser("preparar")
    x.add_argument("alvo")
    x.add_argument("--quadros", type=int, default=12)
    x.add_argument("--pasta", default="fontes")
    x = s.add_parser("buscar")
    x.add_argument("textos", nargs="+")
    x.add_argument("--n", type=int, default=10)
    x = s.add_parser("comparar")
    x.add_argument("clipe")
    x.add_argument("candidatos", nargs="+")
    a = p.parse_args()
    if a.cmd == "checar":
        sys.exit(0 if checar() else 1)
    if a.cmd == "buscar":
        return buscar(a)
    if cv2 is None or not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        checar()
        sys.exit("Instale o que falta e tente de novo.")
    try:
        preparar(a) if a.cmd == "preparar" else comparar(a)
    except RuntimeError as erro:
        sys.exit(f"FALHOU  {erro}")


if __name__ == "__main__":
    main()
