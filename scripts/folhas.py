"""Folhas de contato: a live vista de cima, um quadro a cada N segundos, com o horário escrito em cada quadro.

Serve pra achar o que a transcrição não pega: corrida, missão, perseguição, lugar novo do mapa (muita coisa boa
acontece com o streamer quieto ou gritando de um jeito que a escuta não entende). E, com intervalo curto num pedaço
só, pra acertar o segundo exato em que o corte começa e termina.

  folhas LIVE                                    a live inteira, um quadro a cada 30 s (30 quadros por folha)
  folhas LIVE --de 01:12:00 --ate 01:15:00 --a-cada 5    só esse pedaço, um quadro a cada 5 s

Baixa uma versão leve do vídeo (360p, sem som) uma vez só e reaproveita.
"""
import subprocess

from comum import duracao, hms, ler_json, rodar, ytdlp

COLUNAS, LINHAS = 6, 5           # 30 quadros por folha
QW, QH = 320, 180                # tamanho de cada quadro


def video_leve(pasta):
    """Vídeo de 360p sem som da live inteira (algumas centenas de MB numa live de 3 h)."""
    pronto = pasta / "video_leve.ok"
    achados = [p for p in pasta.glob("video_leve.*") if p.suffix not in (".part", ".ytdl", ".temp", ".ok")]
    if pronto.exists() and achados:
        return achados[0]
    print("\n[folhas] Baixando uma versão leve do vídeo (360p, só a imagem, uma vez só)…", flush=True)
    url = ler_json(pasta / "info.json", {})["url"]
    rodar(ytdlp() + ["-f", "bv*/b/wv*/w", "-S", "res:360", "--no-playlist", "--no-warnings", "-q", "--progress",
                     "--newline", "--progress-delta", "15", "--progress-template",
                     "download:      baixado %(progress._percent_str)s", "--continue",
                     "-o", str(pasta / "video_leve.%(ext)s"), url])
    achados = [p for p in pasta.glob("video_leve.*") if p.suffix not in (".part", ".ytdl", ".temp", ".ok")]
    if not achados or not duracao(achados[0]):
        raise SystemExit("NÃO CONSEGUI BAIXAR o vídeo leve dessa live. Rode 'instalar' (atualiza o baixador) "
                         "e o mesmo comando de novo.")
    pronto.write_text("ok")
    return achados[0]


def _rotulo(tempo):
    """Nome de arquivo sem ':' (o Windows não aceita): 01h12m03s."""
    h, m, s = hms(tempo).split(":")
    return f"{h}h{m}m{s}s"


def pasta_das_folhas(pasta, a_cada, de, ate):
    fim = "fim" if ate is None else _rotulo(ate)
    return pasta / "folhas" / f"a_cada_{a_cada:g}s_de_{_rotulo(de)}_a_{fim}"


def fazer_folhas(pasta, a_cada=30, de=0.0, ate=None):
    import cv2
    import numpy as np
    video = video_leve(pasta)
    total = duracao(video) or float(ler_json(pasta / "info.json", {}).get("duration") or 0)
    fim = min(ate, total) if ate else total
    if fim <= de:
        raise SystemExit(f"O pedaço pedido ({hms(de)} a {hms(fim)}) está fora da live (ela tem {hms(total)}).")
    saida = pasta_das_folhas(pasta, a_cada, de, ate)
    saida.mkdir(parents=True, exist_ok=True)
    for velha in saida.glob("*.jpg"):
        velha.unlink()
    n_quadros = int((fim - de) // a_cada) + 1
    por_folha = COLUNAS * LINHAS
    print(f"\n[folhas] {n_quadros} quadros, de {hms(de)} a {hms(fim)}, um a cada {a_cada:g} s…", flush=True)
    filtro = (f"fps=1/{a_cada:g}:round=down,scale={QW}:{QH}:force_original_aspect_ratio=decrease,"
              f"pad={QW}:{QH}:(ow-iw)/2:(oh-ih)/2")
    proc = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{de:.2f}", "-i", str(video), "-t", f"{fim - de:.2f}",
                             "-vf", filtro, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    tamanho = QW * QH * 3
    quadros, folhas, k = [], [], 0

    def fechar_folha():
        if not quadros:
            return
        vazio = np.zeros((QH, QW, 3), np.uint8)
        linhas = -(-len(quadros) // COLUNAS)  # última folha: só as linhas usadas
        grade = quadros + [vazio] * (linhas * COLUNAS - len(quadros))
        img = np.vstack([np.hstack(grade[r * COLUNAS:(r + 1) * COLUNAS]) for r in range(linhas)])
        t0 = de + (len(folhas) * por_folha) * a_cada
        t1 = t0 + (len(quadros) - 1) * a_cada
        arq = saida / f"folha_{len(folhas) + 1:02d}_{_rotulo(t0)}_a_{_rotulo(t1)}.jpg"
        cv2.imwrite(str(arq), img, [cv2.IMWRITE_JPEG_QUALITY, 85])
        folhas.append((arq, t0, t1))
        quadros.clear()

    while True:
        bruto = proc.stdout.read(tamanho)
        if len(bruto) < tamanho:
            break
        q = np.frombuffer(bruto, np.uint8).reshape(QH, QW, 3).copy()
        texto = hms(de + k * a_cada)
        cv2.rectangle(q, (0, 0), (118, 30), (0, 0, 0), -1)
        cv2.putText(q, texto, (6, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (0, 230, 255), 2, cv2.LINE_AA)
        cv2.rectangle(q, (0, 0), (QW - 1, QH - 1), (60, 60, 60), 1)
        quadros.append(q)
        k += 1
        if len(quadros) == por_folha:
            fechar_folha()
            print(f"      folha {len(folhas)} pronta (até {hms(folhas[-1][2])})", flush=True)
    fechar_folha()
    proc.wait()
    if not folhas:
        raise SystemExit("Não consegui tirar nenhum quadro desse pedaço do vídeo.")
    print(f"\n{len(folhas)} folhas em {saida}", flush=True)
    for arq, t0, t1 in folhas:
        print(f"  {arq.name}   ({hms(t0)} a {hms(t1)})")
    return folhas
