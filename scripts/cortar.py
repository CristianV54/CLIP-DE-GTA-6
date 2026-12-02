"""Passos 3 e 4: junta as notas que a IA deu, fica com os melhores e monta os cortes verticais.

Cada corte: câmera do streamer em cima, jogo embaixo, título de gancho, legenda palavra por palavra
e um .txt com a legenda do post e as hashtags.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

from comum import (CORTES, YUNET, gravar_json, hms, ler_json, nome_criador, nome_legivel, rodar, segundos,  # noqa: F401
                   tem, ytdlp)

FONTES = Path(__file__).resolve().parent.parent / "fontes"
L, A = 1080, 1920          # vídeo vertical
CAM_H = 768                # faixa da câmera em cima
JOGO_H = A - CAM_H         # faixa do jogo embaixo


# ================================================================ escolher
CHAVES = {"inicio": ("inicio", "início", "start", "comeco", "começo", "de"),
          "fim": ("fim", "end", "final", "ate", "até"),
          "nota": ("nota", "score", "pontos", "pontuacao", "pontuação"),
          "titulo": ("titulo", "título", "title", "gancho", "hook"),
          "post": ("post", "legenda", "caption", "descricao", "descrição"),
          "arquivo": ("arquivo", "nome", "nome_arquivo", "file", "filename")}
TITULO_MAX = 45   # título maior que isso quebra em duas linhas e cobre o jogo
NOTA_BOA = 70     # abaixo disso o corte não para ninguém no feed


def ler_tolerante(arq):
    """A IA às vezes escreve o JSON com ```json, vírgula sobrando ou comentário. Aceita tudo isso."""
    t = Path(arq).read_text(encoding="utf-8", errors="ignore").strip()
    t = re.sub(r"^```[a-zA-Z]*\s*|\s*```$", "", t)
    for tentativa in (t, None):
        if tentativa is None:
            ini = [i for i in (t.find("["), t.find("{")) if i >= 0]
            fim = max(t.rfind("]"), t.rfind("}"))
            if not ini or fim < 0:
                return None
            tentativa = re.sub(r"//[^\n]*", "", t[min(ini):fim + 1])
            tentativa = re.sub(r",\s*([\]}])", r"\1", tentativa)
        try:
            d = json.loads(tentativa)
        except json.JSONDecodeError:
            continue
        if isinstance(d, dict):
            d = d.get("momentos") or d.get("cortes") or d.get("moments") or [d]
        return d if isinstance(d, list) else None
    return None


def _campo(m, nome):
    for k in CHAVES[nome]:
        if k in m and m[k] not in (None, ""):
            return m[k]
    return None


def _titulo_auto(pasta, s, e):
    trans = ler_json(pasta / "transcricao.json", {}).get("segmentos", [])
    falas = [t for a, b, t in trans if s <= a <= e and len(t.split()) >= 3]
    if not falas:
        return "OLHA O QUE ACONTECEU NA LIVE"
    t = max(falas, key=lambda x: (x.count("!") + len(re.findall(r"[A-ZÁÉÍÓÚÃÕÇ]{3,}", x)), len(x)))
    t = re.sub(r"\s+", " ", t).strip(" .,…").upper()
    return (t[:42].rsplit(" ", 1)[0] + "…") if len(t) > 45 else t


def momentos_automaticos(pasta):
    """Sem a IA ter escrito nada: usa os trechos mais quentes (pico de grito/chat) como cortes."""
    cand = ler_json(pasta / "candidatos.json", [])
    nome = ler_json(pasta / "info.json", {}).get("uploader") or ""
    out = []
    for c in cand:
        s, e = max(0, c["pico"] - 15), c["pico"] + 30
        out.append({"inicio": s, "fim": e, "nota": c["calor"], "titulo": _titulo_auto(pasta, s, e),
                    "post": f"Olha isso na live {('do ' + nome) if nome else ''} 😳 #gta6 #gtavi #gta #cortes #streamer",
                    "_auto": True})
    return out


def escolher(pasta, manter=3, minimo=20, maximo=60, auto=False):
    dur_live = float(ler_json(pasta / "info.json", {}).get("duration") or 10 ** 7)
    brutos, ruins = [], []
    for arq in sorted((pasta / "momentos").glob("*.json")):
        dados = ler_tolerante(arq)
        if dados is None:
            ruins.append(f"{arq.name}: não é um JSON que dá pra ler")
            continue
        brutos += [(arq.stem, m) for m in dados]
    if auto or not brutos:
        if not auto:
            print("A IA não escreveu nenhum momento ainda: usando os trechos mais quentes da live (modo automático).")
        brutos = [("automatico", m) for m in momentos_automaticos(pasta)]
    todos = []
    for origem, m in brutos:
        try:
            s, e = segundos(_campo(m, "inicio")), segundos(_campo(m, "fim"))
        except (TypeError, ValueError, AttributeError):
            ruins.append(f"{origem}: tempo que não entendi em {str(m)[:70]}")
            continue
        if e < s:
            s, e = e, s
        s, e = max(0.0, s), min(dur_live, e)
        if e - s < minimo:
            e = min(dur_live, s + minimo)
        if e - s > maximo:
            e = s + maximo
        try:
            nota = float(str(_campo(m, "nota") or 70).split("/")[0])
        except ValueError:
            nota = 70.0
        titulo = str(_campo(m, "titulo") or "").strip() or _titulo_auto(pasta, s, e)
        post = str(_campo(m, "post") or "").strip()
        if "#gta6" not in post.lower():
            post = (post + " #gta6 #gtavi #gta #cortes").strip()
        arquivo = str(_campo(m, "arquivo") or "").strip()
        todos.append({**m, "titulo": titulo, "post": post, "nota": nota, "arquivo": arquivo,
                      "_s": s, "_e": e, "_bloco": origem})
    if ruins:
        print("ATENÇÃO, pulei:", *ruins, sep="\n  ")
    todos.sort(key=lambda m: -m["nota"])
    escolhidos = []
    for m in todos:
        if any(m["_s"] < o["_e"] and o["_s"] < m["_e"] for o in escolhidos):
            continue  # sobrepõe um corte melhor
        escolhidos.append(m)
        if len(escolhidos) >= manter:
            break
    escolhidos.sort(key=lambda m: m["_s"])
    gravar_json(pasta / "escolhidos.json", {"possiveis": len(todos), "cortes": escolhidos})
    print(f"\nAchei {len(todos)} momentos possíveis e fiquei com os {len(escolhidos)} melhores:")
    for i, m in enumerate(escolhidos, 1):
        print(f"  {i}. [{hms(m['_s'])}–{hms(m['_e'])}] nota {m['nota']:.0f}  {m.get('titulo', '')}")
    avisos = []
    if len(todos) <= manter and not auto and len(todos) > 0:
        avisos.append(f"a IA escreveu só {len(todos)} momentos pra {manter} cortes: não sobrou nenhum pra descartar "
                      "(escreva uns 2 a mais do que a pessoa pediu)")
    for i, m in enumerate(escolhidos, 1):
        if m["nota"] < NOTA_BOA and not m.get("_auto"):
            avisos.append(f"corte {i} tem nota {m['nota']:.0f}: abaixo de {NOTA_BOA} quase ninguém para no feed")
        if len(m["titulo"]) > TITULO_MAX:
            avisos.append(f"corte {i}: título com {len(m['titulo'])} letras (máximo {TITULO_MAX}), vai quebrar em "
                          "duas linhas e cobrir o jogo. Encurte no momentos/*.json e rode escolher de novo")
    if avisos:
        print("\nATENÇÃO:", *avisos, sep="\n  - ")
    return escolhidos


# ================================================================ câmera do streamer
def achar_camera(video):
    """Procura o rosto em 14 quadros do trecho e devolve a caixa (x, y, l, a) do rosto mais frequente."""
    import cv2
    import numpy as np
    cap = cv2.VideoCapture(str(video))
    W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
    esc = 960 / W
    det = cv2.FaceDetectorYN.create(str(YUNET), "", (960, int(H * esc)), 0.75)
    caixas = []
    grises = []
    for k in range(14):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(n * (k + 0.5) / 14))
        ok, q = cap.read()
        if not ok:
            continue
        grises.append(cv2.cvtColor(q, cv2.COLOR_BGR2GRAY).astype(np.float32))
        _, rostos = det.detect(cv2.resize(q, (960, int(H * esc))))
        for r in rostos if rostos is not None else []:
            if r[14] >= 0.75 and r[3] / esc > H * 0.05:
                caixas.append([v / esc for v in r[:4]])
    cap.release()
    if len(caixas) < 3:
        return W, H, None, None
    c = np.array(caixas)
    centros = c[:, :2] + c[:, 2:] / 2
    med = np.median(centros, axis=0)
    perto = c[np.linalg.norm(centros - med, axis=1) < W * 0.08]
    if len(perto) < 3:
        return W, H, None, None
    rosto = np.median(perto, axis=0)
    if rosto[3] > H * 0.22:  # rosto grande = não é a caixinha da câmera (podcast, live só de câmera): imagem inteira
        return W, H, None, None
    return W, H, rosto, _moldura(grises, rosto)


def _moldura(grises, rosto):
    """Acha as bordas da caixinha da câmera: a borda que fica PARADA em todos os quadros (o jogo muda, a moldura não).
    Devolve (x0, x1, y0, y1) por dentro da moldura, ou None se não achar as 4 bordas (aí vale o recorte pelo rosto)."""
    import numpy as np
    fx, fy, fw, fh = [int(v) for v in rosto]
    gx = np.median([np.abs(np.diff(q, axis=1)) for q in grises], axis=0)
    gy = np.median([np.abs(np.diff(q, axis=0)) for q in grises], axis=0)

    def borda(perfil, lo, hi):
        lo, hi = max(lo, 0), min(hi, len(perfil))
        if hi - lo < 4:
            return None
        seg = perfil[lo:hi]
        i = int(np.argmax(seg))
        return lo + i if seg[i] > 3 * np.median(seg) + 8 else None

    ex = borda(gx[fy:fy + fh, :].mean(0), fx - int(2.0 * fw), fx)
    dx = borda(gx[fy:fy + fh, :].mean(0), fx + fw, fx + int(2.0 * fw))
    ey = borda(gy[:, fx:fx + fw].mean(1), fy - int(1.6 * fh), fy)
    dy = borda(gy[:, fx:fx + fw].mean(1), fy + fh, fy + int(1.6 * fh))
    if None in (ex, dx, ey, dy):
        return None
    return ex + 5, dx - 3, ey + 4, dy - 3  # um respiro pra moldura não entrar no corte


def _par(v):
    return int(v) // 2 * 2


def filtro(W, H, rosto, moldura=None):
    if rosto is None:  # sem câmera: jogo inteiro no meio, fundo desfocado
        return ("[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:3[bg];"
                "[0:v]scale=1080:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1,format=yuv420p,ass=legenda.ass:fontsdir=fontes[v]")
    fx, fy, fw, fh = rosto
    if moldura:  # achou a caixinha: recorta só por dentro dela, com o rosto no alto do quadro
        x0, x1, y0, y1 = moldura
        cw = x1 - x0
        ch = cw * CAM_H / L
        if ch > y1 - y0:
            ch, cw = y1 - y0, (y1 - y0) * L / CAM_H
        cx = min(max(fx + fw / 2 - cw / 2, x0), x1 - cw)
        cy = min(max(fy + fh * 0.40 - ch / 2, y0), y1 - ch)
    else:
        cw = min(W, max(fw * 3.2, 200))
        ch = cw * CAM_H / L
        if ch > H:
            ch, cw = H, H * L / CAM_H
        cx = min(max(fx + fw / 2 - cw / 2, 0), W - cw)
        cy = min(max(fy + fh * 0.65 - ch / 2, 0), H - ch)
    gw = min(W, H * L / JOGO_H)
    gx = (W - gw) / 2
    return (f"[0:v]crop={_par(cw)}:{_par(ch)}:{_par(cx)}:{_par(cy)},scale={L}:{CAM_H},setsar=1[cam];"
            f"[0:v]crop={_par(gw)}:{_par(H)}:{_par(gx)}:0,scale={L}:{JOGO_H},setsar=1[jogo];"
            f"[cam][jogo]vstack=inputs=2,format=yuv420p,ass=legenda.ass:fontsdir=fontes[v]")


# ================================================================ legenda
def _ass_tempo(t):
    t = max(0.0, t)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def _limpo(txt):
    return txt.replace("{", "(").replace("}", ")").replace("\\", "/").strip()


def audio_16k(arquivo):
    """O ffmpeg lê o áudio (não depende do leitor do faster-whisper, que quebra entre versões)."""
    import numpy as np
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(arquivo), "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.int16).astype(np.float32) / 32768


MODELO_LEGENDA = "large-v3"   # o 'small' errava muito em fala gritada; o large-v3 erra bem menos
RESERVA_LEGENDA = "small"     # se o computador não aguentar o grande
_modelos = {}


def carregar_modelo(modelo):
    """Carrega uma vez só por rodada. Na primeira vez baixa (o large-v3 tem uns 3 GB). Se não der, usa o small."""
    from faster_whisper import WhisperModel
    if modelo in _modelos:
        return _modelos[modelo]
    try:
        m = WhisperModel(modelo, device="cpu", compute_type="int8", local_files_only=True)
    except Exception:
        tamanho = " (uns 3 GB)" if modelo.startswith("large") else ""
        print(f"      baixando o modelo de legenda {modelo}{tamanho}, uma vez só…", flush=True)
        try:
            m = WhisperModel(modelo, device="cpu", compute_type="int8")
        except Exception as e:
            if modelo == RESERVA_LEGENDA:
                raise
            print(f"      não deu pra usar o {modelo} ({type(e).__name__}): usando o {RESERVA_LEGENDA}, "
                  "a legenda pode ter mais erros", flush=True)
            m = carregar_modelo(RESERVA_LEGENDA)
    _modelos[modelo] = m
    return m


def palavras_do_trecho(video, idioma, modelo=MODELO_LEGENDA):
    try:
        m = carregar_modelo(modelo)
        segs, _ = m.transcribe(audio_16k(video), language=idioma, word_timestamps=True, vad_filter=True,
                               condition_on_previous_text=False)
        segs = list(segs)
    except MemoryError:
        if modelo == RESERVA_LEGENDA:
            raise
        print(f"      faltou memória pro {modelo}: usando o {RESERVA_LEGENDA}", flush=True)
        _modelos[modelo] = carregar_modelo(RESERVA_LEGENDA)
        return palavras_do_trecho(video, idioma, RESERVA_LEGENDA)
    return [(w.start, w.end, w.word.strip()) for s in segs for w in (s.words or []) if w.word.strip()]


ESTILO = "2"  # muda quando o visual muda: os cortes feitos com o visual antigo são refeitos

# largura de cada letra da Montserrat ExtraBold (em milésimos do tamanho da fonte), pra o título caber certinho
_LARG = {**dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", (786, 769, 730, 826, 672, 642, 770, 806, 339, 557, 752, 610, 954,
                                                  806, 846, 737, 846, 740, 647, 635, 786, 766, 1184, 737, 693, 679))),
         **dict(zip("0123456789", (685, 405, 599, 603, 700, 607, 649, 632, 669, 649))),
         " ": 291, ".": 283, ",": 283, "!": 301, "?": 597, ":": 283, ";": 283, "'": 242, '"': 462, "-": 388,
         "(": 369, ")": 369, "%": 897, "º": 432, "°": 417, "/": 415, "&": 752}
TITULO_MAIOR, TITULO_MENOR = 92, 62   # tamanho da letra do título (a legenda das falas é 80)
LARGURA_TITULO = L - 2 * 40 - 2 * 18  # tela menos margens menos a borda da caixa vermelha


def _largura(texto, tamanho):
    import unicodedata
    base = unicodedata.normalize("NFKD", texto)
    return sum(_LARG.get(c, 700) for c in base if not unicodedata.combining(c)) * tamanho / 1000


def montar_titulo(titulo):
    """Título o maior possível: numa linha se couber grande, senão em duas linhas equilibradas.
    Devolve (texto com \\N na quebra, tamanho da letra)."""
    t = " ".join(titulo.split())
    uma = min(TITULO_MAIOR, LARGURA_TITULO * 1000 / max(1, _largura(t, 1000)))
    if uma >= 76:
        return t, int(uma)
    palavras = []
    for w in t.split():  # "GTA 6", "2º LUGAR"… não se separam na quebra de linha
        if palavras and (palavras[-1].upper() == "GTA" or re.fullmatch(r"\d+[ºª°]?", palavras[-1])):
            palavras[-1] += " " + w
        else:
            palavras.append(w)
    melhor = None
    for k in range(1, len(palavras)):
        a, b = " ".join(palavras[:k]), " ".join(palavras[k:])
        maior = max(_largura(a, 1000), _largura(b, 1000))
        if melhor is None or maior < melhor[0]:
            melhor = (maior, f"{a}\\N{b}")
    if not melhor:
        return t, max(TITULO_MENOR, int(uma))
    duas = min(TITULO_MAIOR, LARGURA_TITULO * 1000 / melhor[0])
    return melhor[1], int(max(TITULO_MENOR, duas))


_PALAVRAO = re.compile(r"^(porra+|caralh\w*|cacete|merda|fod[aeio]\w*|put[ao]s?|putaria|buceta|cu|viad[ao]s?|"
                       r"arrombad\w*|desgra[cç]\w*|bosta|pqp|fdp|vsf|krl|crl|vtnc|tnc)$", re.I)


def censurar(texto):
    """Troca uma letra do palavrão por * na legenda (o áudio não muda): CARALHO -> C*RALHO."""
    import unicodedata
    def uma(m):
        w = m.group(0)
        base = unicodedata.normalize("NFKD", w).encode("ascii", "ignore").decode().lower()
        if not _PALAVRAO.match(base):
            return w
        for i, c in enumerate(w[1:], 1):
            if c.lower() in "aeiouáéíóúâêôãõ":
                return w[:i] + "*" + w[i + 1:]
        return w[0] + "*" + w[2:] if len(w) > 2 else w[0] + "*"
    return re.sub(r"[^\W\d_]+", uma, texto)


def escrever_ass(caminho, titulo, palavras, dur, com_camera, sem_palavrao=True):
    limpa = (lambda t: _limpo(censurar(t))) if sem_palavrao else _limpo
    texto_titulo, tam = montar_titulo(limpa(titulo).upper())
    # com câmera: a caixa do título fica toda em cima da câmera (embaixo do rosto), sem cobrir o jogo
    y_titulo = CAM_H - 26 if com_camera else 600
    y_leg = CAM_H + int(JOGO_H * 0.62) if com_camera else 1480
    linhas = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {L}", f"PlayResY: {A}", "WrapStyle: 0", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
        "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
        "MarginL, MarginR, MarginV, Encoding",
        f"Style: Gancho,Montserrat ExtraBold,{tam},&H00FFFFFF,&H00FFFFFF,&H000000E6,&H000000E6,0,0,0,0,100,100,0,0,3,18,0,2,40,40,0,1",
        "Style: Leg,Montserrat ExtraBold,80,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,7,3,5,40,40,0,1",
        "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
        f"Dialogue: 1,{_ass_tempo(0)},{_ass_tempo(dur)},Gancho,,0,0,0,,{{\\pos(540,{y_titulo})}}{texto_titulo}",
    ]
    grupos = [palavras[i:i + 3] for i in range(0, len(palavras), 3)]
    for g, grupo in enumerate(grupos):
        prox = grupos[g + 1][0][0] if g + 1 < len(grupos) else dur
        for k, (s, e, _) in enumerate(grupo):
            fim = grupo[k + 1][0] if k + 1 < len(grupo) else (prox if prox - e < 0.6 else e + 0.25)
            txt = " ".join(("{\\c&H00E5FF&}" if j == k else "{\\c&HFFFFFF&}") + limpa(w).upper()
                           for j, (_, _, w) in enumerate(grupo))
            linhas.append(f"Dialogue: 0,{_ass_tempo(s)},{_ass_tempo(fim)},Leg,,0,0,0,,{{\\pos(540,{y_leg})}}{txt}")
    Path(caminho).write_text("\n".join(linhas) + "\n", encoding="utf-8")


# ================================================================ baixar só o pedaço
FORMATO = "bv*[height<=1080][vcodec^=avc1]+ba[ext=m4a]/bv*[height<=1080]+ba/b[height<=1080]/b"


def trecho_inteiro(arq, s, e):
    """O pedaço baixado tem vídeo e a duração do corte (um download interrompido deixa um pedaço curto)."""
    from comum import duracao
    d = duracao(arq)
    return tem_video(arq) and d is not None and d >= (e - s) * 0.9


def tem_video(arq):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-count_packets", "-show_entries",
                        "stream=nb_read_packets", "-of", "csv=p=0", str(arq)], capture_output=True, text=True)
    return r.stdout.strip().isdigit() and int(r.stdout.strip()) > 10


def _rodar_com_limite(cmd, limite):
    """Roda e devolve a última linha de erro. Se passar do limite, encerra o programa E o ffmpeg que ele abriu
    (o ffmpeg travado esperando o Kick não morre sozinho)."""
    import os
    import signal
    kw = {"creationflags": 0x00000200} if os.name == "nt" else {"start_new_session": True}
    proc = subprocess.Popen([str(c) for c in cmd], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, **kw)
    try:
        _, err = proc.communicate(timeout=limite)
        return ((err or "").strip().splitlines() or [""])[-1]
    except subprocess.TimeoutExpired:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
        else:
            os.killpg(proc.pid, signal.SIGKILL)
        proc.communicate()
        return f"travou por {limite // 60} min"


def _pegar(link, arquivo=None, tentativas=3):
    """Baixa um endereço (lista ou pedaço de vídeo), com novas tentativas. Usa o curl (vem no Mac, no Windows 10+
    e no Linux) e, se não tiver, o próprio Python."""
    import time
    import urllib.request
    for k in range(tentativas):
        try:
            if tem("curl"):
                r = subprocess.run(["curl", "-fsSL", "--max-time", "120", link] + (["-o", str(arquivo)] if arquivo else []),
                                   capture_output=True, check=True)
                return r.stdout.decode("utf-8", "ignore") if not arquivo else True
            with urllib.request.urlopen(link, timeout=120) as resp:
                dados = resp.read()
            if arquivo:
                Path(arquivo).write_bytes(dados)
                return True
            return dados.decode("utf-8", "ignore")
        except Exception:
            time.sleep(3 * (k + 1))
    return None


def lista_hls(url):
    """Lista de pedaços (link, início, duração) de uma live em HLS (Kick, Twitch), SEM os anúncios.
    O Kick às vezes cola um anúncio de 30 s no começo da lista (pedaços de outro endereço, separados por uma
    quebra). Com ele, o download sai vazio, trava ou sai 30 s deslocado. Devolve None se não for HLS."""
    from collections import Counter
    from urllib.parse import urljoin
    r = subprocess.run(ytdlp() + ["-f", "b[height<=1080]/b", "-g", "--no-playlist", "--no-warnings", url],
                       capture_output=True, text=True)
    links = [l for l in r.stdout.split() if l.startswith("http")]
    if len(links) != 1:
        return None
    texto = _pegar(links[0])
    if not texto or "#EXTM3U" not in texto or "#EXT-X-STREAM-INF" in texto:
        return None
    blocos, dur = [[]], None  # cada quebra (#EXT-X-DISCONTINUITY) começa um bloco novo
    for linha in texto.splitlines():
        linha = linha.strip()
        if linha == "#EXT-X-DISCONTINUITY":
            blocos.append([])
        elif linha.startswith("#EXTINF:"):
            dur = float(linha[8:].split(",")[0])
        elif linha and not linha.startswith("#") and dur is not None:
            blocos[-1].append((urljoin(links[0], linha), dur))
            dur = None
    pasta_de = lambda link: link.rsplit("/", 1)[0]
    principal = Counter(pasta_de(l) for b in blocos for l, _ in b).most_common(1)
    if not principal:
        return None
    # fica só com os blocos da live (o endereço da maioria dos pedaços); bloco de anúncio vem de outro endereço
    pedacos, t = [], 0.0
    for b in blocos:
        if b and Counter(pasta_de(l) for l, _ in b).most_common(1)[0][0] == principal[0][0]:
            for link, d in b:
                pedacos.append((link, t, d))
                t += d
    return pedacos or None


def baixar_hls(url, s, e, destino, pedacos=None):
    """Baixa só os pedaços da lista que cobrem o corte (sem anúncio) e junta. Rápido e no segundo certo."""
    pedacos = pedacos or lista_hls(url)
    if not pedacos:
        return False
    usar = [(l, t) for l, t, d in pedacos if t < e and t + d > s]
    if not usar:
        return False
    tmp = destino.parent / "hls"
    tmp.mkdir(exist_ok=True)
    junto = tmp / "junto.ts"
    try:
        with open(junto, "wb") as saida:
            for k, (link, _) in enumerate(usar):
                arq = tmp / f"{k:03d}.ts"
                if not _pegar(link, arq):
                    return False
                saida.write(arq.read_bytes())
        parcial = destino.with_name(destino.stem + ".baixando.mp4")  # só vira o arquivo final quando termina
        rodar(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{s - usar[0][1]:.3f}", "-i", junto, "-t", f"{e - s:.2f}",
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-c:a", "aac", "-b:a", "256k", parcial])
        parcial.replace(destino)
    except subprocess.CalledProcessError:
        return False
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return destino.exists() and tem_video(destino)


def baixar_trecho(pasta, url, s, e, destino):
    """Baixa só os segundos do corte. 1º jeito: o baixador pede só o pedaço. 2º jeito: o ffmpeg pula direto pro
    minuto certo no link do vídeo. Nunca baixa a live inteira (uma live de 10 h teria dezenas de GB)."""
    import time
    print("      baixando só esse pedaço do vídeo…", flush=True)
    if baixar_hls(url, s, e, destino):  # live em HLS (Kick, Twitch): pela lista, sem anúncio
        return
    destino.unlink(missing_ok=True)
    erro = ""
    for tentativa in range(1, 4):  # o Kick às vezes falha ou trava um pedaço e na tentativa seguinte vai normal
        erro = _rodar_com_limite(ytdlp() + ["-f", FORMATO, "--no-playlist", "--no-warnings", "-q",
                                            "--download-sections", f"*{s:.2f}-{e:.2f}", "--force-keyframes-at-cuts",
                                            "--merge-output-format", "mp4", "-o", str(destino), url], 600)
        if destino.exists() and tem_video(destino):
            return
        destino.unlink(missing_ok=True)
        for resto in destino.parent.glob(destino.name + ".part*"):
            resto.unlink(missing_ok=True)
        if tentativa < 3:
            print(f"      não veio ({erro[:120] or 'sem mensagem'}), tentando de novo…", flush=True)
            time.sleep(10 * tentativa)
    print("      tentando de outro jeito (pulando direto pro minuto do corte)…", flush=True)
    r = subprocess.run(ytdlp() + ["-f", FORMATO, "-g", "--no-playlist", "--no-warnings", url],
                       capture_output=True, text=True)
    links = [l for l in r.stdout.split() if l.startswith("http")]
    if links:
        entrada = []
        for l in links[:2]:
            entrada += ["-ss", f"{s:.2f}", "-i", l]
        mapa = ["-map", "0:v:0", "-map", f"{len(links[:2]) - 1}:a:0?"]
        try:
            rodar(["ffmpeg", "-y", "-loglevel", "error", *entrada, "-t", f"{e - s:.2f}", *mapa,
                   "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-c:a", "aac", "-b:a", "256k", destino],
                  timeout=1800)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            pass
    if destino.exists() and tem_video(destino):
        return
    destino.unlink(missing_ok=True)
    raise SystemExit("NÃO CONSEGUI BAIXAR esse pedaço do vídeo. Rode 'instalar' (atualiza o baixador) e depois "
                     "'fazer' de novo: os cortes que já ficaram prontos não são refeitos.")


# ================================================================ onde os cortes ficam
def definir_saida(pasta, criador=None, live=None):
    """Pasta de saída: cortes/CRIADOR/LIVE. Fica guardada no info.json pra todo 'fazer' cair no mesmo lugar.
    Devolve True se mudou."""
    info = ler_json(pasta / "info.json", {})
    atual = info.get("saida") or {}
    novo = dict(atual)
    if criador:
        novo["criador"] = nome_legivel(criador, 50)
    if live:
        novo["live"] = nome_legivel(live, 50)
    if not novo.get("criador"):
        novo["criador"] = nome_criador(info.get("uploader") or info.get("channel"))
    if not novo.get("live"):
        base = nome_legivel(info.get("title"), 40) or "LIVE"
        base = base if base.startswith("LIVE") else f"LIVE {base}"
        nome, n = base, 1
        while _dona(CORTES / novo["criador"] / nome) not in (None, info.get("id")):
            n += 1  # duas lives com o mesmo título: LIVE X, LIVE X 2…
            nome = f"{base} {n}"
        novo["live"] = nome
    if novo != atual:
        info["saida"] = novo
        gravar_json(pasta / "info.json", info)
    return novo != atual


def _dona(pasta_saida):
    """Id da live que já usa essa pasta de saída (None se ninguém usa)."""
    return ler_json(pasta_saida / ".live.json", {}).get("id")


def pasta_saida(pasta):
    definir_saida(pasta)
    s = ler_json(pasta / "info.json", {})["saida"]
    return CORTES / s["criador"] / s["live"]


def nomes_dos_cortes(escolhidos):
    """Nome curto que explica o corte (nunca 'corte 01'): o 'arquivo' que a IA deu, senão o título."""
    nomes = []
    for i, m in enumerate(escolhidos, 1):
        base = nome_legivel(m.get("arquivo") or m.get("titulo"), 40) or f"CORTE {i:02d}"
        nome, n = base, 1
        while nome in nomes:
            n += 1
            nome = f"{base} {n}"
        nomes.append(nome)
    return nomes


def pasta_do_corte(pasta, s, e):
    """Pasta de trabalho de um corte, pelo horário dele (não pela posição): tirar um momento da lista não faz os
    outros serem baixados e montados de novo."""
    chave = f"{s:.2f}-{e:.2f}"
    tdir = pasta / "trechos" / f"{hms(s).replace(':', '')}_{hms(e).replace(':', '')}_{int(s * 100) % 100:02d}"
    if not tdir.exists():  # reaproveita o que já foi baixado (inclusive nas pastas corte_01… da versão antiga)
        for velho in list(pasta.glob("corte_*")) + list((pasta / "trechos").glob("*")):
            de = velho / "de.txt"
            if velho.is_dir() and de.exists() and de.read_text() == chave:
                tdir.parent.mkdir(exist_ok=True)
                shutil.move(str(velho), str(tdir))
                break
    tdir.mkdir(parents=True, exist_ok=True)
    return tdir


def _limpar_pasta_vazia(pasta_saida):
    """Depois de mover os cortes pra outra pasta, apaga a antiga se só sobrou a marca da live."""
    if pasta_saida.is_dir() and {p.name for p in pasta_saida.iterdir()} <= {".live.json", ".DS_Store"}:
        shutil.rmtree(pasta_saida, ignore_errors=True)
        try:
            pasta_saida.parent.rmdir()  # a do criador, se ficou vazia
        except OSError:
            pass


def cortes_prontos(pasta):
    return [Path(f) for f in ler_json(pasta / "saida.json", {}).get("arquivos", []) if Path(f).exists()]


# ================================================================ fazer
def fazer(pasta, modelo_legenda=MODELO_LEGENDA, sem_palavrao=True):
    info = ler_json(pasta / "info.json", {})
    escolhidos = ler_json(pasta / "escolhidos.json", {}).get("cortes")
    if not escolhidos:
        raise SystemExit("Nenhum corte escolhido ainda. Rode antes: clip.py escolher " + pasta.name)
    idioma = ler_json(pasta / "transcricao.json", {}).get("idioma")
    destino = pasta_saida(pasta)
    destino.mkdir(parents=True, exist_ok=True)
    gravar_json(destino / ".live.json", {"id": info.get("id"), "titulo": info.get("title"), "url": info.get("url")})
    anteriores = cortes_prontos(pasta)
    feitos = []
    for i, (m, nome) in enumerate(zip(escolhidos, nomes_dos_cortes(escolhidos)), 1):
        s, e = m["_s"], m["_e"]
        print(f"\n[4/4] Corte {i}/{len(escolhidos)}: {nome}  ({hms(s)}–{hms(e)})", flush=True)
        tdir = pasta_do_corte(pasta, s, e)
        saida = destino / f"{nome}.mp4"
        post = (f"{m.get('titulo', '')}\n\n{m.get('post', '').strip()}\n\n"
                f"Corte da live de {info.get('uploader') or info.get('channel')}: {info.get('webpage_url') or info['url']}\n")
        assinatura = f"{s:.2f}-{e:.2f}-{m.get('titulo', '')}-v{ESTILO}{'' if sem_palavrao else '-palavrao'}"
        feito = tdir / "feito.txt"
        if feito.exists() and feito.read_text(encoding="utf-8") == assinatura:
            antes = Path((tdir / "saida.txt").read_text(encoding="utf-8")) if (tdir / "saida.txt").exists() else None
            if not saida.exists() and antes and antes.exists():  # mesmo corte, nome ou pasta nova: só move
                shutil.move(str(antes), str(saida))
                antes.with_suffix(".txt").unlink(missing_ok=True)
            if saida.exists() and trecho_inteiro(saida, s, e):
                saida.with_suffix(".txt").write_text(post, encoding="utf-8")
                (tdir / "saida.txt").write_text(str(saida), encoding="utf-8")
                print("      já estava pronto", flush=True)
                feitos.append(saida)
                continue
        trecho = tdir / "trecho.mp4"
        if (tdir / "de.txt").exists() and (tdir / "de.txt").read_text() != f"{s:.2f}-{e:.2f}":
            trecho.unlink(missing_ok=True)  # o momento mudou: baixa o pedaço novo
        if trecho.exists() and not trecho_inteiro(trecho, s, e):
            trecho.unlink()  # incompleto (download interrompido): baixa de novo
        if not trecho.exists():
            baixar_trecho(pasta, info["url"], s, e, trecho)
            (tdir / "de.txt").write_text(f"{s:.2f}-{e:.2f}")
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                    "csv=p=0", str(trecho)], capture_output=True, text=True).stdout.strip())
        print("      procurando a câmera do streamer…")
        W, H, rosto, moldura = achar_camera(trecho)
        guardada = ler_json(pasta / "camera.json", {})
        if rosto is None and not guardada:  # procura a câmera nos outros pedaços já baixados dessa live
            for outro in sorted((pasta / "trechos").glob("*/trecho.mp4")):
                if outro != trecho and trecho_inteiro(outro, 0, 5):
                    W2, H2, r2, m2 = achar_camera(outro)
                    if r2 is not None and (W2, H2) == (W, H):
                        guardada = {"W": W2, "H": H2, "rosto": [float(v) for v in r2],
                                    "moldura": [int(v) for v in m2] if m2 else None}
                        gravar_json(pasta / "camera.json", guardada)
                        break
        if rosto is not None:  # guarda onde a câmera fica nessa live
            gravar_json(pasta / "camera.json", {"W": W, "H": H, "rosto": [float(v) for v in rosto],
                                                "moldura": [int(v) for v in moldura] if moldura else None})
        elif guardada.get("W") == W and guardada.get("H") == H:
            # nesse trecho o rosto não apareceu bem (virou, abaixou), mas a câmera da live continua no mesmo lugar
            rosto, moldura = guardada["rosto"], (tuple(guardada["moldura"]) if guardada["moldura"] else None)
            print("      rosto não apareceu bem aqui: usando a posição da câmera dos outros cortes dessa live")
        print("      câmera do streamer achada: câmera em cima, jogo embaixo" if rosto is not None
              else "      sem caixinha de câmera: imagem inteira no meio com fundo desfocado", flush=True)
        print(f"      legenda palavra por palavra (modelo {modelo_legenda})…", flush=True)
        palavras = palavras_do_trecho(trecho, idioma, modelo_legenda)
        escrever_ass(tdir / "legenda.ass", m.get("titulo", ""), palavras, dur, rosto is not None, sem_palavrao)
        (tdir / "fontes").mkdir(exist_ok=True)
        for fonte in FONTES.glob("*.ttf"):
            shutil.copy(fonte, tdir / "fontes" / fonte.name)
        rodar(["ffmpeg", "-y", "-loglevel", "error", "-i", "trecho.mp4", "-filter_complex",
               filtro(W, H, rosto, moldura), "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-preset", "slow",
               "-crf", "14", "-r", "60", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart",
               str(saida.resolve())], cwd=tdir)
        saida.with_suffix(".txt").write_text(post, encoding="utf-8")
        feito.write_text(assinatura, encoding="utf-8")
        (tdir / "saida.txt").write_text(str(saida), encoding="utf-8")
        feitos.append(saida)
        print(f"      PRONTO: {saida}", flush=True)
    for velho in anteriores:  # cortes de uma rodada anterior que não foram escolhidos de novo
        if velho not in feitos:
            velho.unlink(missing_ok=True)
            velho.with_suffix(".txt").unlink(missing_ok=True)
    gravar_json(pasta / "saida.json", {"pasta": str(destino), "arquivos": [str(f) for f in feitos]})
    for antiga in {v.parent for v in anteriores} - {destino}:
        _limpar_pasta_vazia(antiga)
    print(f"\n{len(feitos)} cortes prontos pra postar em {destino}")
    return feitos
