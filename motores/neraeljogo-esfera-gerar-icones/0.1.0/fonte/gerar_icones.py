"""Gera o ícone do Jogo das Esferas (APK e web) — 21/12/2026.

Arte: recorte da tela de carregamento do NERAEL (img/portal_exato.webp) focado nas 3 esferas
primárias (amarela, azul, rosa) em volta da esfera roxa central, com a órbita — sobre um degradê
radial roxo-profundo nas cores do portal. O texto "NERAEL" da arte fica de fora (ilegível em ícone).

Saídas (commitadas no repositório; o build do APK só copia, não precisa de Python/PIL):
  android-app/res/mipmap-*/ic_launcher.png, ic_launcher_round.png, ic_launcher_foreground.png
  android-app/res/drawable*/splash.png      (tela de abertura do app)
  img/icone-192.png, img/icone-512.png, img/icone-mascara-512.png   (versão web / PWA)
  android-app/icone-1024.png                (original em alta, para documentação/loja)
Uso: python android-app/gerar_icones.py   (requer Pillow)"""
import math, os
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FUNDO = (8, 5, 28)                      # #08051C — mesma cor da borda do ícone e do fundo do adaptativo
CX, CY, LADO = 830, 240, 360            # centro e lado do recorte das esferas na arte 1672×941


def arte(S=1024):
    im = Image.open(os.path.join(RAIZ, 'img', 'portal_exato.webp')).convert('RGB')
    bg = Image.new('RGB', (S, S)); px = bg.load()
    for y in range(S):
        for x in range(S):
            r = min(1.0, math.hypot(x - S / 2, y - S * .48) / (S * .72)); a = (1 - r) ** 1.6
            px[x, y] = (int(FUNDO[0] + 70 * a), int(FUNDO[1] + 22 * a), int(FUNDO[2] + 120 * a))
    fr = im.crop((CX - LADO // 2, CY - LADO // 2, CX + LADO // 2, CY + LADO // 2)).resize((S, S), Image.LANCZOS)
    fr = ImageEnhance.Contrast(fr).enhance(1.06)
    m = Image.new('L', (S, S), 0); ImageDraw.Draw(m).ellipse((S * .1, S * .1, S * .9, S * .9), fill=255)
    bg.paste(fr, (0, 0), m.filter(ImageFilter.GaussianBlur(S * .075)))
    return bg


def mascara(sz, redondo):
    m = Image.new('L', (sz * 4, sz * 4), 0); d = ImageDraw.Draw(m)
    if redondo: d.ellipse((0, 0, sz * 4 - 1, sz * 4 - 1), fill=255)
    else: d.rounded_rectangle((0, 0, sz * 4 - 1, sz * 4 - 1), radius=sz * 4 * .22, fill=255)
    return m.resize((sz, sz), Image.LANCZOS)


def salvar(im, *caminho):
    p = os.path.join(RAIZ, *caminho); os.makedirs(os.path.dirname(p), exist_ok=True); im.save(p); return p


def main():
    A = arte(1024)
    salvar(A, 'android-app', 'icone-1024.png')
    dens = {'mdpi': 1, 'hdpi': 1.5, 'xhdpi': 2, 'xxhdpi': 3, 'xxxhdpi': 4}
    for nome, k in dens.items():
        s = round(48 * k)
        ic = A.resize((s, s), Image.LANCZOS).convert('RGBA')
        q = ic.copy(); q.putalpha(mascara(s, False)); salvar(q, 'android-app', 'res', 'mipmap-' + nome, 'ic_launcher.png')
        r = ic.copy(); r.putalpha(mascara(s, True)); salvar(r, 'android-app', 'res', 'mipmap-' + nome, 'ic_launcher_round.png')
        # adaptativo (Android 8+): camada da frente de 108 dp; o aparelho mostra só o miolo de ~72 dp,
        # então a arte ocupa 76/108 e a sobra é a cor de fundo (igual à borda da arte — emenda invisível)
        f = round(108 * k); fg = Image.new('RGBA', (f, f), FUNDO + (255,)); a = round(f * 76 / 108)
        fg.paste(A.resize((a, a), Image.LANCZOS), ((f - a) // 2, (f - a) // 2)); salvar(fg, 'android-app', 'res', 'mipmap-' + nome, 'ic_launcher_foreground.png')
    tamanhos = {'drawable': (480, 320), 'drawable-land-mdpi': (480, 320), 'drawable-land-hdpi': (800, 480), 'drawable-land-xhdpi': (1280, 720),
                'drawable-land-xxhdpi': (1600, 960), 'drawable-land-xxxhdpi': (1920, 1280), 'drawable-port-mdpi': (320, 480),
                'drawable-port-hdpi': (480, 800), 'drawable-port-xhdpi': (720, 1280), 'drawable-port-xxhdpi': (960, 1600), 'drawable-port-xxxhdpi': (1280, 1920)}
    for pasta, (w, h) in tamanhos.items():   # tela de abertura: fundo do jogo + ícone redondo no centro
        sp = Image.new('RGB', (w, h), (6, 4, 24)); s = round(min(w, h) * .42)
        ic = A.resize((s, s), Image.LANCZOS); sp.paste(ic, ((w - s) // 2, (h - s) // 2), mascara(s, True))
        salvar(sp, 'android-app', 'res', pasta, 'splash.png')
    for s in (192, 512):
        q = A.resize((s, s), Image.LANCZOS).convert('RGBA'); q.putalpha(mascara(s, False)); salvar(q, 'img', 'icone-%d.png' % s)
    salvar(A.resize((512, 512), Image.LANCZOS), 'img', 'icone-mascara-512.png')   # "maskable": quadrado cheio
    print('ícones gerados')


if __name__ == '__main__':
    main()
