"""
Toca a abertura em video (sons/abertura.mp4 + sons/abertura.wav) numa janela sem bordas,
por cima de tudo, no centro da tela. Aparece e some suavemente; clique para pular.
Uso: pythonw abertura_video.py
Gerar/trocar o trecho: preparar-abertura.bat (ou preparar_abertura.py --inicio X --fim Y)
"""
import os
import queue
import threading
import time
import tkinter as tk
import wave

import av
import numpy as np
from PIL import ImageTk

PASTA = os.path.dirname(os.path.abspath(__file__))
VIDEO = os.path.join(PASTA, "sons", "abertura.mp4")
SOM = os.path.join(PASTA, "sons", "abertura.wav")
VOLUME = 0.8
FADE = 0.35


def tocar_som(parar):
    try:
        import sounddevice as sd
        with wave.open(SOM) as w:
            dados = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
            dados = dados.reshape(-1, w.getnchannels()).astype(np.float32) / 32768.0 * VOLUME
            sd.play(dados, w.getframerate())
        while sd.get_stream().active and not parar.is_set():
            time.sleep(0.05)
        sd.stop()
    except Exception:
        pass


def decodificar(fila, parar):
    """Le os quadros em segundo plano e entrega (tempo, imagem PIL) na fila."""
    try:
        c = av.open(VIDEO)
        v = c.streams.video[0]
        v.thread_type = "AUTO"
        t0 = None
        for f in c.decode(v):
            if parar.is_set():
                break
            t = float(f.pts * v.time_base)
            t0 = t if t0 is None else t0
            fila.put((t - t0, f.to_image()))
        c.close()
    except Exception:
        pass
    fila.put(None)


def main():
    if not os.path.exists(VIDEO):
        return
    with av.open(VIDEO) as c:
        v = c.streams.video[0]
        larg, alt = v.codec_context.width, v.codec_context.height
    try:
        with wave.open(SOM) as w:                  # a duracao vem do som do trecho
            dur = w.getnframes() / w.getframerate()
    except Exception:
        dur = 8.0

    parar = threading.Event()
    fila = queue.Queue(maxsize=48)
    threading.Thread(target=decodificar, args=(fila, parar), daemon=True).start()

    raiz = tk.Tk()
    raiz.overrideredirect(True)
    raiz.attributes("-topmost", True)
    raiz.attributes("-alpha", 0.0)
    raiz.configure(bg="black")
    x = (raiz.winfo_screenwidth() - larg) // 2
    y = (raiz.winfo_screenheight() - alt) // 2
    raiz.geometry(f"{larg}x{alt}+{x}+{max(0, y)}")
    tela = tk.Label(raiz, bg="black", bd=0)
    tela.pack()

    def fechar(_=None):
        parar.set()
        raiz.destroy()

    raiz.bind("<Button-1>", fechar)
    estado = {"inicio": None, "proximo": None, "foto": None, "fim": False}

    def quadro():
        if parar.is_set():
            return
        if estado["inicio"] is None:              # comeca som e relogio juntos
            estado["inicio"] = time.perf_counter()
            threading.Thread(target=tocar_som, args=(parar,), daemon=True).start()
        t = time.perf_counter() - estado["inicio"]
        # pega o quadro mais recente cujo tempo ja chegou (descarta atrasados)
        while not estado["fim"]:
            if estado["proximo"] is None:
                try:
                    estado["proximo"] = fila.get_nowait()
                except queue.Empty:
                    break
                if estado["proximo"] is None:
                    estado["fim"] = True
                    break
            ts, img = estado["proximo"]
            if ts > t:
                break
            estado["foto"] = ImageTk.PhotoImage(img)
            tela.configure(image=estado["foto"])
            estado["proximo"] = None
        if t < FADE:
            raiz.attributes("-alpha", t / FADE)
        elif t > dur - FADE:
            raiz.attributes("-alpha", max(0.0, (dur - t) / FADE))
        else:
            raiz.attributes("-alpha", 1.0)
        if t >= dur or (estado["fim"] and estado["proximo"] is None and t > dur - 0.05):
            fechar()
            return
        raiz.after(8, quadro)

    # espera o primeiro quadro estar pronto para nao comecar com tela preta
    limite = time.perf_counter() + 2.0

    def esperar():
        if fila.qsize() >= 6 or time.perf_counter() > limite:
            quadro()
        else:
            raiz.after(20, esperar)

    raiz.after(20, esperar)
    raiz.mainloop()
    parar.set()


if __name__ == "__main__":
    main()
