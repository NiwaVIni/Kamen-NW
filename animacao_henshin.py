"""
Animacao de transformacao no estilo anime japones (heroi mascarado ORIGINAL).
Uso: pythonw animacao_henshin.py [som.wav]

Seis cortes de "camera" (~7 s), com barras de cinema:
 1. cidade a noite, lua, vento; o heroi em silhueta, o cinto acende
 2. close na mao erguendo o cartao brilhante (linhas de foco, reflexo de lente)
 3. close no cinto: o cartao entra -> quadro de impacto invertido + tremor
 4. plano medio: pilar de energia, raios, o traje se forma e a armadura surge peca por peca
 5. close no capacete: o visor em V acende com estrela de luz
 6. pose final diante da lua, faiscas caindo e o titulo "HENSHIN!" batendo na tela
Clique para pular. Versao anterior (sem cortes): backup/animacao_henshin_v4.8.py
"""
import math
import random
import sys
import threading
import tkinter as tk
import wave

W, H = 960, 540
BARRA = 46                   # barras pretas de cinema
FPS = 60
DURACAO = 7.2
CORTES = (1.2, 2.0, 2.75, 3.95, 4.75)

MAGENTA = "#ff1f8e"
MAGENTA_ESCURO = "#9c0f57"
ROSA = "#ff8cc6"
PRATA = "#d9dde6"
PRATA_ESCURO = "#8d93a3"
PRETO = "#17171f"
SILHUETA = "#2a2238"
CIANO = "#7dfcff"
BRANCO = "#ffffff"
TINTA = "#0b0b14"
TRAJE = "#232336"            # traje (cel shading: base / sombra / luz de contorno)
TRAJE_SOMBRA = "#131322"
TRAJE_LUZ = "#7a80b8"
CAPACETE = "#2b2b40"
OLHO_APAGADO = "#1b2a33"            # cor do traco (line art)
CEU_TOPO = "#04041a"
CEU_BASE = "#3a1450"


# ------------------------------- utilidades -------------------------------
def tocar(caminho):
    try:
        import numpy as np
        import sounddevice as sd
        with wave.open(caminho) as w:
            dados = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
            dados = dados.reshape(-1, w.getnchannels())
            sd.play(dados.astype(np.float32) / 32768.0 * 0.8, w.getframerate())
            sd.wait()
    except Exception:
        pass


def cor(c1, c2, t):
    t = max(0.0, min(1.0, t))
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(x + (y - x) * t) for x, y in zip(a, b))


def suave(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def fase(t, ini, fim):
    """0 antes de ini, 1 depois de fim, suave no meio."""
    return suave((t - ini) / (fim - ini))


def quadros_chave(t, chaves):
    """chaves = [(tempo, (x, y)), ...] -> posicao interpolada suavemente."""
    if t <= chaves[0][0]:
        return chaves[0][1]
    for (t1, p1), (t2, p2) in zip(chaves, chaves[1:]):
        if t <= t2:
            k = suave((t - t1) / (t2 - t1))
            return (p1[0] + (p2[0] - p1[0]) * k, p1[1] + (p2[1] - p1[1]) * k)
    return chaves[-1][1]


def ik(ombro, alvo, l1, l2, lado):
    """Cinematica inversa de 2 ossos: devolve (cotovelo, mao) alcancavel."""
    ox, oy = ombro
    dx, dy = alvo[0] - ox, alvo[1] - oy
    d = max(1e-3, min(math.hypot(dx, dy), l1 + l2 - 1e-3))
    base = math.atan2(dy, dx)
    cos_a = max(-1.0, min(1.0, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)))
    a = base + lado * math.acos(cos_a)
    cot = (ox + math.cos(a) * l1, oy + math.sin(a) * l1)
    mao = (ox + math.cos(base) * d, oy + math.sin(base) * d)
    return cot, mao


ARMADURA_COMPLETA = dict(traje=1, cinto=1, botas=1, peito=1, ombros=1, capacete=1, chifres=1)


# ------------------------------- a animacao -------------------------------
class Anime:
    def __init__(self, raiz):
        self.raiz = raiz
        self.c = tk.Canvas(raiz, width=W, height=H, bg="#000000", highlightthickness=0)
        self.c.pack()
        self.t0 = None
        self.n = 0                       # numero do quadro (para efeitos que piscam)
        self.cx, self.cy, self.s = W / 2, H / 2, 1.0
        r = random.Random(7)
        self.estrelas = [(r.uniform(0, W), r.uniform(BARRA, H * 0.6), r.choice((1, 1, 2))) for _ in range(45)]
        self.predios = []
        x = -20
        while x < W + 20:
            lw = r.uniform(40, 95)
            alt = r.uniform(60, 210)
            janelas = [(x + 6 + i * 12, H - BARRA - alt + 10 + j * 16, r.random() < 0.12)
                       for i in range(int((lw - 10) // 12)) for j in range(int((alt - 20) // 16))
                       if r.random() < 0.22]
            self.predios.append((x, lw, alt, janelas))
            x += lw + r.uniform(-8, 6)
        self.vento = [(r.uniform(0, W + 400), r.uniform(BARRA + 10, H - BARRA - 10), r.uniform(80, 240),
                       r.uniform(700, 1300)) for _ in range(16)]
        self.faiscas = [(r.uniform(0, W), r.uniform(0, H), r.uniform(40, 130), r.uniform(10, 40),
                         r.uniform(0, 6.3), r.uniform(3, 8), r.choice((MAGENTA, ROSA, BRANCO, CIANO)))
                        for _ in range(70)]

    # --------------------------- camera e desenho basico ---------------------------
    def camera(self, sx, sy, s, foco=(0, 0)):
        """Coloca o ponto `foco` do heroi na posicao (sx, sy) da tela, com escala s."""
        self.s = s
        self.cx = sx - foco[0] * s
        self.cy = sy - foco[1] * s

    def P(self, x, y):
        return (self.cx + x * self.s, self.cy + y * self.s)

    def lw(self):
        return max(2, min(7, int(2.0 * self.s)))

    def poli(self, pts, preenche, contorno=TINTA, liso=False):
        flat = [v for x, y in pts for v in self.P(x, y)]
        self.c.create_polygon(flat, fill=preenche, outline=contorno, width=self.lw() if contorno else 1,
                              smooth=liso, splinesteps=10)

    def osso(self, a, b, larg, preenche, borda=TINTA):
        x1, y1 = self.P(*a)
        x2, y2 = self.P(*b)
        if borda:
            self.c.create_line(x1, y1, x2, y2, fill=borda, width=(larg + 5) * self.s, capstyle="round")
        self.c.create_line(x1, y1, x2, y2, fill=preenche, width=larg * self.s, capstyle="round")

    def oval(self, x, y, r, preenche, contorno=TINTA, larg=None):
        px, py = self.P(x, y)
        rr = r * self.s
        self.c.create_oval(px - rr, py - rr, px + rr, py + rr, fill=preenche, outline=contorno,
                           width=larg if larg is not None else (self.lw() if contorno else 1))

    # --------------------------- cenarios e efeitos ---------------------------
    def ceu(self, topo=CEU_TOPO, base=CEU_BASE, estrelas=True):
        n = 22
        for i in range(n):
            y1 = i * H / n
            self.c.create_rectangle(0, y1, W, y1 + H / n + 1, fill=cor(topo, base, i / (n - 1)), outline="")
        if estrelas:
            for x, y, r in self.estrelas:
                brilho = 0.5 + 0.5 * math.sin(self.n * 0.15 + x)
                self.c.create_oval(x - r, y - r, x + r, y + r, fill=cor("#5a5a8a", BRANCO, brilho), outline="")

    def lua(self, x, y, r):
        for k in range(6, 0, -1):          # halo em aneis
            rr = r * (1 + 0.16 * k)
            self.c.create_oval(x - rr, y - rr, x + rr, y + rr, fill=cor(CEU_BASE, "#fff2c4", 0.07 * (7 - k)),
                               outline="")
        self.c.create_oval(x - r, y - r, x + r, y + r, fill="#fff6dc", outline="")
        for dx, dy, rc in ((-0.3, -0.2, 0.18), (0.25, 0.15, 0.12), (-0.05, 0.4, 0.1)):
            self.c.create_oval(x + dx * r - rc * r, y + dy * r - rc * r, x + dx * r + rc * r, y + dy * r + rc * r,
                               fill="#efe2bc", outline="")

    def cidade(self):
        chao = H - BARRA
        for x, lw, alt, janelas in self.predios:
            self.c.create_rectangle(x, chao - alt, x + lw, chao, fill="#0b0a1c", outline="#231b48")
            for wx, wy, ciano in janelas:
                self.c.create_rectangle(wx, wy, wx + 5, wy + 7, fill=CIANO if ciano else "#ffd27a", outline="")
        self.c.create_line(0, chao - 1, W, chao - 1, fill=MAGENTA_ESCURO, width=2)

    def vento_linhas(self, t, cor_l="#4b3d85"):
        for x0, y, comp, vel in self.vento:
            x = (x0 - vel * t) % (W + 400) - 200
            self.c.create_line(x, y, x + comp, y, fill=cor_l, width=2)

    def linhas_foco(self, cx, cy, cor_l, n=44, r_in=200):
        """Linhas de concentracao do anime (shuchusen), sorteadas a cada 2 quadros."""
        r = random.Random(self.n // 2)
        R = 1300
        for _ in range(n):
            a = r.uniform(0, 2 * math.pi)
            da = r.uniform(0.004, 0.02)
            ri = r_in * r.uniform(0.75, 1.5)
            self.c.create_polygon(cx + math.cos(a - da) * R, cy + math.sin(a - da) * R,
                                  cx + math.cos(a + da) * R, cy + math.sin(a + da) * R,
                                  cx + math.cos(a) * ri, cy + math.sin(a) * ri, fill=cor_l, outline="")

    def raio(self, x1, y1, x2, y2, cor_brilho, r, larg=3):
        pts = [(x1, y1)]
        d = math.hypot(x2 - x1, y2 - y1)
        nx, ny = -(y2 - y1) / (d or 1), (x2 - x1) / (d or 1)
        for i in range(1, 8):
            f = i / 8
            off = r.uniform(-d * 0.13, d * 0.13)
            pts.append((x1 + (x2 - x1) * f + nx * off, y1 + (y2 - y1) * f + ny * off))
        pts.append((x2, y2))
        flat = [v for p in pts for v in p]
        self.c.create_line(flat, fill=cor_brilho, width=larg + 6, joinstyle="round")
        self.c.create_line(flat, fill=BRANCO, width=larg, joinstyle="round")

    def estrela_luz(self, x, y, tam, cor_l):
        """Reflexo de lente em cruz (estrela de 4 pontas) com brilho."""
        if tam <= 1:
            return
        for k, f in ((3, 0.5), (2, 0.32), (1, 0.18)):
            rr = tam * f
            self.c.create_oval(x - rr, y - rr, x + rr, y + rr, fill=cor(TINTA, cor_l, 0.25 * (4 - k)), outline="")
        lg = tam * 0.07
        self.c.create_polygon(x - tam, y, x, y - lg, x + tam, y, x, y + lg, fill=BRANCO, outline="")
        self.c.create_polygon(x, y - tam * 0.75, x - lg, y, x, y + tam * 0.75, x + lg, y, fill=BRANCO, outline="")
        rr = tam * 0.1
        self.c.create_oval(x - rr, y - rr, x + rr, y + rr, fill=BRANCO, outline="")

    def brilho(self, x, y, r, cor_l, fundo=TINTA):
        for k in range(4, 0, -1):
            rr = r * k / 4
            self.c.create_oval(x - rr, y - rr, x + rr, y + rr, fill=cor(fundo, cor_l, 0.25 * (5 - k)), outline="")

    def explosao(self, x, y, p, n=14, r1=40, r2=320, cor_l=MAGENTA):
        for i in range(n):
            a = i * 2 * math.pi / n + 0.2
            a1, a2 = r1 + r2 * 0.5 * p, r1 + r2 * p
            self.c.create_line(x + math.cos(a) * a1, y + math.sin(a) * a1, x + math.cos(a) * a2,
                               y + math.sin(a) * a2, fill=cor(BRANCO, cor_l, p), width=max(1, 7 * (1 - p)))

    def cartao(self, x, y, giro, t):
        w, h = 18 * abs(giro) + 2, 26
        x1, y1 = self.P(x - w, y - h)
        x2, y2 = self.P(x + w, y + h)
        pulso = 0.5 + 0.5 * math.sin(t * 14)
        self.c.create_rectangle(x1, y1, x2, y2, fill=cor(MAGENTA, BRANCO, pulso * 0.4), outline=TINTA,
                                width=self.lw())
        self.c.create_rectangle(x1 + 4 * self.s, y1 + 4 * self.s, x2 - 4 * self.s, y2 - 4 * self.s,
                                outline=BRANCO, width=max(1, int(1.5 * self.s)))
        if abs(giro) > 0.4:
            px, py = self.P(x, y)
            self.c.create_text(px, py, text="✦", fill=BRANCO, font=("Segoe UI Symbol", int(15 * self.s)))

    # --------------------------- o heroi (traco de anime, cel shading) ---------------------------
    # Proporcao de anime (~8 cabecas): cinto em y=0, topo da cabeca -216, pes 206.
    OMBRO_Y = -140
    CABECA_Y = -190

    def membro(self, a, b, ra, rb, cheio, sombra, luz=None):
        """Membro arredondado e afinado (capsula com musculo), sombra do lado direito e luz de contorno."""
        ax, ay = a
        bx, by = b
        dx, dy = bx - ax, by - ay
        comp = math.hypot(dx, dy) or 1.0
        ux, uy = dx / comp, dy / comp
        nx, ny = -uy, ux
        if nx < 0 or (nx == 0 and ny < 0):
            nx, ny = -nx, -ny                           # n aponta para a direita (lado da sombra)
        rm = max(ra, rb) * 1.1
        mx, my = ax + dx * 0.38, ay + dy * 0.38
        pts = [(ax - ux * ra, ay - uy * ra), (ax + nx * ra, ay + ny * ra), (mx + nx * rm, my + ny * rm),
               (bx + nx * rb, by + ny * rb), (bx + ux * rb, by + uy * rb), (bx - nx * rb, by - ny * rb),
               (mx - nx * rm, my - ny * rm), (ax - nx * ra, ay - ny * ra)]
        self.poli(pts, cheio, TINTA, liso=True)
        sp = [(ax + nx * ra * 0.15, ay + ny * ra * 0.15), (mx + nx * rm * 0.3, my + ny * rm * 0.3),
              (bx + nx * rb * 0.15, by + ny * rb * 0.15), (bx + nx * rb * 0.85, by + ny * rb * 0.85),
              (mx + nx * rm * 0.9, my + ny * rm * 0.9), (ax + nx * ra * 0.85, ay + ny * ra * 0.85)]
        self.poli(sp, sombra, "", liso=True)
        if luz:
            linha = [self.P(ax - nx * ra * 0.62, ay - ny * ra * 0.62), self.P(mx - nx * rm * 0.7, my - ny * rm * 0.7),
                     self.P(bx - nx * rb * 0.62, by - ny * rb * 0.62)]
            self.c.create_line([v for p in linha for v in p], fill=luz, width=max(1, int(1.6 * self.s)),
                               smooth=True, capstyle="round")

    def peca(self, k, pts, final, centro, contorno=TINTA, liso=True):
        """Peca de armadura que surge num clarao: comeca branca e maior, assenta na cor final."""
        if k <= 0:
            return
        esc = 1 + 0.4 * (1 - k)
        pts = [(centro[0] + (x - centro[0]) * esc, centro[1] + (y - centro[1]) * esc) for x, y in pts]
        self.poli(pts, cor(BRANCO, final, k), contorno, liso=liso)
        if k < 1:
            px, py = self.P(*centro)
            rr = (25 + 70 * k) * self.s
            self.c.create_oval(px - rr, py - rr, px + rr, py + rr, outline=cor(BRANCO, MAGENTA, k),
                               width=max(1, int(4 * (1 - k) * self.s)))

    def heroi(self, t, e):
        traje = e.get("traje", 0)
        corpo = cor(SILHUETA, TRAJE, traje)
        sombra = cor("#1a1526", TRAJE_SOMBRA, traje)
        luz = cor(MAGENTA, TRAJE_LUZ, traje)               # contraluz magenta -> luz azulada da noite
        listra = cor(corpo, MAGENTA, traje)

        # ---------- pernas ----------
        for lado in (-1, 1):
            quadril, joelho, tornoz = (lado * 17, 10), (lado * 23, 104), (lado * 25, 190)
            self.membro(quadril, joelho, 19, 13, corpo, sombra, luz)
            self.membro(joelho, tornoz, 13, 9, corpo, sombra, luz)
            if traje > 0.3:                                 # listra lateral magenta na coxa
                a, b = self.P(lado * 30, 22), self.P(lado * 33, 88)
                self.c.create_line(*a, *b, fill=listra, width=max(1, int(2.5 * self.s)), capstyle="round")
            k = e.get("botas", 0)
            if k > 0:
                self.peca(k, [(lado * 13, 140), (lado * 37, 140), (lado * 36, 196), (lado * 40, 206),
                              (lado * 10, 206), (lado * 14, 196)], PRATA, (lado * 25, 172))
                self.peca(k, [(lado * 12, 136), (lado * 38, 136), (lado * 37, 146), (lado * 13, 146)],
                          MAGENTA, (lado * 25, 141), liso=False)
                self.peca(k, [(lado * 17, 98), (lado * 30, 98), (lado * 29, 114), (lado * 18, 114)],
                          PRATA, (lado * 23, 106))      # joelheira
            else:
                self.oval(lado * 26, 202, 9, corpo, TINTA)

        # ---------- tronco ----------
        tronco = [(-50, -150), (50, -150), (55, -122), (43, -72), (25, -30), (30, 8), (-30, 8), (-25, -30),
                  (-43, -72), (-55, -122)]
        self.poli(tronco, corpo, TINTA, liso=True)
        self.poli([(10, -148), (50, -150), (55, -122), (43, -72), (25, -30), (30, 8), (12, 8), (14, -40),
                   (22, -95)], sombra, "", liso=True)
        lx = [self.P(-48, -138), self.P(-40, -80), self.P(-24, -30)]
        self.c.create_line([v for p in lx for v in p], fill=luz, width=max(1, int(1.6 * self.s)), smooth=True)
        if traje > 0.3:                                     # abdomen marcado
            for y in (-62, -44, -26):
                a, b = self.P(-14, y), self.P(14, y)
                self.c.create_line(*a, *b, fill=cor(corpo, TINTA, 0.6), width=max(1, int(1.4 * self.s)))
            a, b = self.P(0, -70), self.P(0, -18)
            self.c.create_line(*a, *b, fill=cor(corpo, TINTA, 0.6), width=max(1, int(1.4 * self.s)))

        # ---------- cinto ----------
        cinto = e.get("cinto", 0)
        if cinto > 0:
            self.poli([(-33, -9), (33, -9), (32, 11), (-32, 11)], cor(SILHUETA, PRATA_ESCURO, cinto), TINTA)
            self.poli([(-33, -9), (33, -9), (33, -5), (-33, -5)], cor(SILHUETA, PRATA, cinto), "")
            fivela = e.get("fivela", 0)
            if fivela > 0.05:
                px, py = self.P(0, 1)
                self.brilho(px, py, (26 + 46 * fivela) * self.s, MAGENTA, corpo)
            self.oval(0, 1, 16, cor(SILHUETA, PRATA, cinto))
            self.oval(0, 1, 11, cor(cor(SILHUETA, MAGENTA_ESCURO, cinto), BRANCO, fivela))

        # ---------- peitoral ----------
        k = e.get("peito", 0)
        self.peca(k, [(-46, -148), (46, -148), (48, -120), (36, -98), (14, -90), (0, -96), (-14, -90),
                      (-36, -98), (-48, -120)], MAGENTA, (0, -120))
        self.peca(k, [(-30, -146), (30, -146), (24, -112), (0, -104), (-24, -112)], MAGENTA_ESCURO, (0, -125))
        self.peca(k, [(0, -136), (9, -122), (0, -108), (-9, -122)], CIANO, (0, -122), liso=False)

        # ---------- pescoco ----------
        self.membro((0, -168), (0, -148), 10, 12, corpo, sombra)

        # ---------- bracos ----------
        oy = self.OMBRO_Y
        self.mao_direita = None
        for lado, alvo, dobra in ((1, e.get("mao_d", (66, 8)), -1), (-1, e.get("mao_e", (-66, 8)), 1)):
            ombro = (lado * 50, oy)
            cot, mao = ik(ombro, alvo, 80, 76, dobra)
            self.membro(ombro, cot, 14, 11, corpo, sombra, luz)
            self.membro(cot, mao, 11, 8, corpo, sombra, luz)
            if traje > 0:                                   # bracadeira prateada + luva
                meio = (cot[0] + (mao[0] - cot[0]) * 0.45, cot[1] + (mao[1] - cot[1]) * 0.45)
                self.membro(meio, mao, 11, 9, cor(corpo, PRATA, traje), cor(corpo, PRATA_ESCURO, traje))
                self.oval(mao[0], mao[1], 11, cor(corpo, PRATA, traje))
            else:
                self.oval(mao[0], mao[1], 10, corpo)
            if lado == 1:
                self.mao_direita = mao
            # ombreira
            self.peca(e.get("ombros", 0), [(lado * 30, -158), (lado * 62, -154), (lado * 70, -132), (lado * 60, -118),
                                           (lado * 46, -124)], PRATA, (lado * 54, -138))

        # ---------- cabeca / capacete ----------
        cy = self.CABECA_Y
        # cabeca um pouco maior que o resto (proporcao de heroi de anime): escala em volta do centro da cabeca
        s0, cy0 = self.s, self.cy
        self.cy = cy0 + self.CABECA_Y * s0 * (1 - 1.15)
        self.s = s0 * 1.15
        ka = e.get("chifres", 0)
        if ka > 0:                                          # chifres-antena curtos e afinados (atras do capacete)
            corant = cor(BRANCO, PRATA, ka)
            sobe = 6 * (1 - ka)
            for lado in (-1, 1):
                self.poli([(lado * 2, cy - 20), (lado * 9, cy - 24), (lado * 16, cy - 38 - sobe),
                           (lado * 27, cy - 50 - sobe), (lado * 12, cy - 40 - sobe), (lado * 4, cy - 30)],
                          corant, TINTA, liso=False)
        self.oval(0, cy, 24, corpo, TINTA)
        k = e.get("capacete", 0)
        if k > 0:
            self.peca(k, [(-25, cy - 8), (-20, cy - 24), (0, cy - 30), (20, cy - 24), (25, cy - 8), (24, cy + 12),
                          (14, cy + 26), (0, cy + 30), (-14, cy + 26), (-24, cy + 12)], CAPACETE, (0, cy))
            self.peca(k, [(4, cy - 28), (20, cy - 23), (25, cy - 7), (24, cy + 12), (14, cy + 26), (6, cy + 28),
                          (14, cy + 8)], cor(CAPACETE, TINTA, 0.45), (14, cy), contorno="")
            self.peca(k, [(-8, cy + 13), (8, cy + 13), (7, cy + 26), (0, cy + 29), (-7, cy + 26)], PRATA,
                      (0, cy + 20))                         # placa da boca
            self.peca(k, [(0, cy - 30), (5, cy - 21), (0, cy - 14), (-5, cy - 21)], MAGENTA, (0, cy - 22),
                      liso=False)                           # joia da testa
        if k >= 1:
            for x in (-3, 3):                               # grade da boca
                a, b = self.P(x, cy + 16), self.P(x, cy + 25)
                self.c.create_line(*a, *b, fill=PRATA_ESCURO, width=max(1, int(1.2 * self.s)))
            v = e.get("visor", 0)
            olho = cor(OLHO_APAGADO, CIANO, v)
            if v >= 1:
                olho = cor(CIANO, BRANCO, 0.15 + 0.15 * math.sin(t * 8))
            for lado in (-1, 1):                            # olhos compostos grandes
                self.poli([(lado * 3, cy - 13), (lado * 13, cy - 18), (lado * 23, cy - 10), (lado * 22, cy + 3),
                           (lado * 12, cy + 7), (lado * 4, cy)], olho, TINTA, liso=True)
                if v > 0.3:
                    for f in (0.35, 0.65):                  # facetas
                        a = self.P(lado * (5 + 16 * f), cy - 14 + 2 * f)
                        b = self.P(lado * (5 + 14 * f), cy + 4)
                        self.c.create_line(*a, *b, fill=cor(olho, TINTA, 0.25), width=1)
                    hx, hy = self.P(lado * 10, cy - 11)
                    rr = 2.6 * self.s
                    self.c.create_oval(hx - rr, hy - rr, hx + rr, hy + rr, fill=BRANCO, outline="")
        self.s, self.cy = s0, cy0

    # --------------------------- os cortes ---------------------------
    def corte1(self, u, t):   # cidade a noite, silhueta, o cinto acende
        self.ceu()
        self.lua(W * 0.78, H * 0.27, 52)
        self.cidade()
        self.vento_linhas(t)
        self.camera(W / 2, H / 2 + 14, 0.86 + 0.08 * fase(u, 0, 1.2))
        cinto = fase(u, 0.35, 0.8)
        self.heroi(t, dict(traje=0, cinto=cinto, fivela=cinto * (0.35 + 0.25 * math.sin(t * 9))))

    def corte2(self, u, t):   # close: a mao ergue o cartao
        self.ceu("#0a0420", "#2b0c3a", estrelas=False)
        self.camera(W * 0.56, H * 0.66, 2.2, foco=(100, -262))
        mao = quadros_chave(u, [(0.0, (90, -100)), (0.32, (112, -282))])
        cx, cy = self.P(mao[0], mao[1] - 34)
        self.linhas_foco(cx, cy, cor("#2b0c3a", ROSA, 0.45), r_in=170)
        self.brilho(cx, cy, 150, MAGENTA, "#200830")
        self.heroi(t, dict(traje=0, cinto=1, mao_d=mao))
        giro = math.cos(u * 16) if u < 0.34 else 1.0
        self.cartao(mao[0], mao[1] - 34, giro, t)
        if u > 0.34:
            self.estrela_luz(cx + 18 * self.s, cy - 22 * self.s, 170 * math.sin(math.pi * fase(u, 0.34, 0.7)), MAGENTA)

    def corte3(self, u, t):   # close: cartao entra no cinto -> impacto
        self.camera(W / 2, H / 2 + 20, 3.2)
        bx, by = self.P(0, 3)
        if 0.30 <= u < 0.37:                       # quadro de impacto invertido (preto e branco)
            self.c.create_rectangle(0, 0, W, H, fill="#000000", outline="")
            self.linhas_foco(bx, by, BRANCO, n=70, r_in=60)
            self.c.create_oval(bx - 70, by - 70, bx + 70, by + 70, fill=BRANCO, outline="")
            return
        self.ceu("#0a0420", "#1d0830", estrelas=False)
        apos = u >= 0.37
        self.linhas_foco(bx, by, cor("#1d0830", MAGENTA if apos else PRATA_ESCURO, 0.55), r_in=150)
        if apos:
            p = fase(u, 0.37, 0.75)
            self.brilho(bx, by, 260 * (1 - 0.4 * p), MAGENTA, "#1d0830")
        mao = quadros_chave(u, [(0.0, (95, -125)), (0.30, (14, -6))]) if not apos else (40, -40)
        self.heroi(t, dict(traje=0, cinto=1, fivela=1.0 if apos else 0.2, mao_d=mao, mao_e=(-56, -20)))
        if not apos:
            self.cartao(mao[0] - 8, mao[1] + 2, 1.0, t)
        else:
            self.explosao(bx, by, fase(u, 0.37, 0.72), n=16, r1=60, r2=420)

    def corte4(self, u, t):   # plano medio: energia, raios, armadura surgindo
        self.ceu("#05031a", "#2a0d3e")
        self.cidade()
        self.camera(W / 2, H / 2 + 14, 0.92)
        bx, by = self.P(0, 3)
        if u < 0.65:                               # pilar de luz atras do heroi
            p = u / 0.65
            larg = 230 * (1 - p) + 30
            self.c.create_rectangle(bx - larg, 0, bx + larg, H, fill=cor("#2a0d3e", MAGENTA, 0.55 * (1 - p)),
                                    outline="")
            self.c.create_rectangle(bx - larg * 0.35, 0, bx + larg * 0.35, H, fill=cor(MAGENTA, BRANCO, 1 - p),
                                    outline="")
        est = dict(traje=fase(u, 0.08, 0.42), cinto=1, fivela=1 - 0.5 * u,
                   botas=fase(u, 0.34, 0.5), peito=fase(u, 0.48, 0.64), ombros=fase(u, 0.6, 0.76),
                   capacete=fase(u, 0.74, 0.9), chifres=fase(u, 0.86, 1.0),
                   mao_d=quadros_chave(u, [(0.0, (14, -2)), (0.85, (14, -2)), (1.2, (62, 4))]),
                   mao_e=quadros_chave(u, [(0.0, (-40, -30)), (0.85, (-40, -30)), (1.2, (-64, 6))]))
        self.heroi(t, est)
        if u < 0.95:                               # raios saindo do cinto
            r = random.Random(self.n // 3)
            for i in range(6):
                a = r.uniform(0, 2 * math.pi)
                d = r.uniform(150, 280) * self.s
                self.raio(bx, by, bx + math.cos(a) * d, by + math.sin(a) * d * 1.2,
                          MAGENTA if i % 2 else CIANO, r, 2)
        for i in range(26):                        # espiral de particulas subindo
            subida = (u * 1.3 + i / 26) % 1
            a = i * 0.9 + u * 9
            px, py = self.P(math.cos(a) * (80 + 20 * math.sin(i)), 206 - subida * 440)
            rr = 3 + (i % 3)
            self.c.create_oval(px - rr, py - rr, px + rr, py + rr, fill=CIANO if i % 2 else ROSA, outline="")

    def corte5(self, u, t):   # close no capacete: o visor acende
        self.ceu("#020214", "#0a1830", estrelas=False)
        self.camera(W / 2, H / 2 + 30, 4.3 + 0.4 * u, foco=(0, -190))
        self.linhas_foco(W / 2, H / 2, cor("#0a1830", CIANO, 0.25 + 0.25 * fase(u, 0.2, 0.35)), n=36, r_in=260)
        v = fase(u, 0.2, 0.32)
        est = dict(ARMADURA_COMPLETA, visor=v)
        self.heroi(t, est)
        if u > 0.2:
            k = math.sin(math.pi * fase(u, 0.2, 0.55))
            for lado in (-1, 1):
                ex, ey = self.P(lado * 13, -195)
                self.estrela_luz(ex, ey, 170 * k, CIANO)
            _, ey = self.P(0, -195)
            self.c.create_line(0, ey, W, ey, fill=cor("#0a1830", CIANO, k), width=max(1, int(4 * k)))

    def corte6(self, u, t):   # pose final diante da lua + titulo
        self.ceu()
        self.lua(W / 2, H * 0.33, 118)
        tit = fase(u, 0.35, 0.47)
        self.cidade()
        if tit > 0:                                # "変身" (transformacao) grande ao fundo
            for i, letra in enumerate("変身"):
                self.c.create_text(140, H / 2 - 70 + i * 120, text=letra, fill=cor(CEU_BASE, MAGENTA, tit * 0.8),
                                   font=("Yu Gothic UI", 72, "bold"))
        self.vento_linhas(t, "#3a2f6e")
        self.camera(W / 2, H / 2 + 6, 0.9 - 0.04 * fase(u, 0.3, 2.4))
        est = dict(ARMADURA_COMPLETA, visor=1,
                   mao_d=quadros_chave(u, [(0.0, (62, 4)), (0.28, (190, -232))]),
                   mao_e=quadros_chave(u, [(0.0, (-64, 6)), (0.28, (-62, -4))]))
        self.heroi(t, est)
        if 0.24 < u < 0.7:                         # estrela na mao erguida
            mx, my = self.P(*self.mao_direita)
            self.estrela_luz(mx, my, 120 * math.sin(math.pi * fase(u, 0.24, 0.7)), MAGENTA)
        for x0, y0, vel, amp, fz, tam, cf in self.faiscas:   # faiscas/petalas caindo
            y = (y0 + vel * u) % H
            x = x0 + math.sin(u * 2 + fz) * amp
            a = fz + u * 3
            dx, dy = math.cos(a) * tam, math.sin(a) * tam * 0.45
            self.c.create_polygon(x - dx, y - dy, x - dy, y + dx * 0.45, x + dx, y + dy, x + dy, y - dx * 0.45,
                                  fill=cf, outline="")
        if tit > 0:                                # titulo bate na tela
            tam = int(58 * (1 + 2.2 * (1 - tit)))
            x, y = W / 2, H - BARRA - 52
            fonte = ("Impact", tam, "italic")
            for ox, oy in ((-4, -4), (4, -4), (-4, 4), (4, 4), (0, -5), (0, 5), (-5, 0), (5, 0)):
                self.c.create_text(x + ox, y + oy, text="HENSHIN!", fill=TINTA, font=fonte)
            self.c.create_text(x + 7, y + 7, text="HENSHIN!", fill=MAGENTA_ESCURO, font=fonte)
            self.c.create_text(x, y, text="HENSHIN!", fill=cor(BRANCO, MAGENTA, tit * 0.85), font=fonte)

    # --------------------------- laco principal ---------------------------
    def quadro(self):
        agora = self.raiz.tk.call("clock", "milliseconds") / 1000.0
        if self.t0 is None:
            self.t0 = agora
        t = agora - self.t0
        self.n += 1
        c = self.c
        c.delete("all")

        tremor = 0.0
        if t < CORTES[0]:
            self.corte1(t, t)
        elif t < CORTES[1]:
            self.corte2(t - CORTES[0], t)
        elif t < CORTES[2]:
            u = t - CORTES[1]
            self.corte3(u, t)
            if u >= 0.3:
                tremor = 14 * (1 - fase(u, 0.3, 0.75))
        elif t < CORTES[3]:
            u = t - CORTES[2]
            self.corte4(u, t)
            tremor = 6 * (1 - u / 1.2)
        elif t < CORTES[4]:
            self.corte5(t - CORTES[3], t)
        else:
            u = t - CORTES[4]
            self.corte6(u, t)
            if 0.45 < u < 0.8:
                tremor = 10 * (1 - fase(u, 0.45, 0.8))
        if tremor > 0.5:                           # a "camera" treme
            r = random.Random(self.n)
            c.move("all", r.uniform(-tremor, tremor), r.uniform(-tremor, tremor))
        for corte in CORTES[1:]:                   # clarao branco rapido entre cortes
            if 0 <= t - corte < 0.05:
                c.create_rectangle(0, 0, W, H, fill=BRANCO, outline="")
        c.create_rectangle(0, 0, W, BARRA, fill="#000000", outline="")
        c.create_rectangle(0, H - BARRA, W, H, fill="#000000", outline="")

        if t < 0.25:
            self.raiz.attributes("-alpha", t / 0.25)
        elif t > DURACAO - 0.6:
            self.raiz.attributes("-alpha", max(0.0, (DURACAO - t) / 0.6))
        else:
            self.raiz.attributes("-alpha", 1.0)
        if t >= DURACAO:
            self.raiz.destroy()
            return
        gasto = self.raiz.tk.call("clock", "milliseconds") / 1000.0 - agora
        self.raiz.after(max(1, int(1000 / FPS - gasto * 1000)), self.quadro)


def main():
    if len(sys.argv) > 1 and sys.argv[1]:
        threading.Thread(target=tocar, args=(sys.argv[1],), daemon=True).start()
    raiz = tk.Tk()
    raiz.overrideredirect(True)
    raiz.attributes("-topmost", True)
    raiz.attributes("-alpha", 0.0)
    raiz.configure(bg="#000000")
    x = (raiz.winfo_screenwidth() - W) // 2
    y = (raiz.winfo_screenheight() - H) // 2
    raiz.geometry(f"{W}x{H}+{x}+{max(0, y)}")
    raiz.bind("<Button-1>", lambda e: raiz.destroy())  # clique para pular
    Anime(raiz).quadro()
    raiz.mainloop()


if __name__ == "__main__":
    main()
