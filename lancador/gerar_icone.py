"""Desenha o icone do lancador (KamenNW.ico): circulo com um microfone estilizado e um 'H'.
Desenho original e generico (nao usa nenhum personagem)."""
import os
from PIL import Image, ImageDraw

T = 256
img = Image.new("RGBA", (T, T), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.ellipse((8, 8, T - 8, T - 8), fill=(20, 20, 28, 255), outline=(220, 30, 60, 255), width=14)
d.ellipse((34, 34, T - 34, T - 34), outline=(255, 200, 40, 255), width=6)
# microfone
d.rounded_rectangle((100, 58, 156, 150), radius=28, fill=(235, 235, 245, 255))
d.arc((80, 100, 176, 178), start=0, end=180, fill=(235, 235, 245, 255), width=10)
d.rectangle((123, 176, 133, 198), fill=(235, 235, 245, 255))
d.rectangle((98, 196, 158, 206), fill=(235, 235, 245, 255))
# H no microfone
d.rectangle((112, 80, 120, 128), fill=(220, 30, 60, 255))
d.rectangle((136, 80, 144, 128), fill=(220, 30, 60, 255))
d.rectangle((112, 100, 144, 108), fill=(220, 30, 60, 255))
saida = os.path.join(os.path.dirname(os.path.abspath(__file__)), "KamenNW.ico")
img.save(saida, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print("icone:", saida)
