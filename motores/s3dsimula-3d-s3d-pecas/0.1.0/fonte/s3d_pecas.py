# Peças 3D em CSS do S3D (geram HTML para o s3d.js montar). Claude, 16/11/2026.

def cx(x, y, z, w, h, d, cor, inner='', cor2=None, t='', extra=''):
    c2 = f';--c2:{cor2}' if cor2 else ''
    tt = f' data-t="{t}"' if t else ''
    return f'<div class="cx" data-b="{x} {y} {z} {w} {h} {d}"{tt} style="--c:{cor}{c2};{extra}">{inner}</div>'

def cil(x, y, z, r, d, cor, topo=None, inner='', t='', extra=''):
    ct = f';--ct:{topo}' if topo else ''
    tt = f' data-t="{t}"' if t else ''
    return f'<div class="cil" data-c="{x} {y} {z} {r} {d}"{tt} style="--c:{cor}{ct};{extra}">{inner}</div>'

def silk(x, y, txt, tam=9, cor='rgba(255,255,255,.92)', rot=0, peso=700):
    r = f'transform:rotate({rot}deg);transform-origin:left top;' if rot else ''
    return f'<span class="silk" style="left:{x}px;top:{y}px;font-size:{tam}px;color:{cor};font-weight:{peso};{r}">{txt}</span>'

def brilho(x, y, r, cor, z=6):
    return (f'<div class="brilho" style="left:{x-r}px;top:{y-r}px;width:{2*r}px;height:{2*r}px;'
            f'background:radial-gradient(circle,{cor} 0%,transparent 68%);transform:translateZ({z}px)"></div>')

FUROS = '<div class="furos" style="position:absolute;inset:1px 2px"></div>'
PINOS_DIP = 'repeating-linear-gradient(90deg,#d9dde2 0 5px,transparent 5px 10px)'

def uno(x, y, led_l=True):
    """Arduino Uno R3 (68,6 x 53,4 mm em escala 4 px/mm), modelo próprio do S3D."""
    d = []
    d.append(silk(132, 60, 'ARDUINO', 12, peso=800))
    d.append(silk(150, 74, 'UNO', 26, peso=800))
    d.append(silk(104, 22, 'SCL SDA AREF GND 13 12 ~11 ~10 ~9 8 &nbsp; 7 ~6 ~5 4 ~3 2 TX1 RX0', 6.2))
    d.append(silk(170, 34, 'DIGITAL (PWM~)', 7.5))
    d.append(silk(112, 182, 'IOREF RESET 3.3V 5V GND GND VIN', 5.8))
    d.append(silk(206, 182, 'A0&nbsp; A1&nbsp; A2&nbsp; A3&nbsp; A4&nbsp; A5', 5.8))
    d.append(silk(130, 170, 'POWER', 7.5)); d.append(silk(214, 170, 'ANALOG IN', 7.5))
    d.append(silk(60, 104, 'ATMEGA16U2', 6, 'rgba(255,255,255,.6)'))
    d.append(silk(232, 132, 'ICSP', 7))
    # cabeçotes
    d.append(cx(100, 5, 0, 172, 11, 20, '#151515', FUROS, '#0c0c0c'))
    d.append(cx(112, 195, 0, 82, 11, 20, '#151515', FUROS, '#0c0c0c'))
    d.append(cx(204, 195, 0, 62, 11, 20, '#151515', FUROS, '#0c0c0c'))
    d.append(cx(246, 88, 0, 22, 32, 18, '#151515', FUROS, '#0c0c0c'))
    # USB-B, conector de energia, regulador
    usb_topo = '<div style="position:absolute;inset:4px;border-radius:3px;background:linear-gradient(135deg,#f3f5f7,#9aa3ad)"></div>'
    d.append(cx(-30, 24, 0, 66, 50, 42, '#d4d9df', usb_topo, '#8d969f'))
    d.append(cx(-18, 148, 0, 58, 38, 40, '#1d1d1d', '<div style="position:absolute;left:-2px;top:9px;width:20px;height:20px;border-radius:50%;background:#000;border:3px solid #333"></div>', '#111'))
    d.append(cx(36, 164, 0, 26, 20, 7, '#1b1b1b', '', '#0e0e0e'))
    # ATmega328P DIP-28 + pernas
    chip_topo = ('<div style="position:absolute;left:4px;top:9px;width:9px;height:12px;border-radius:0 9px 9px 0;background:#0b0b0b"></div>'
                 + silk(20, 6, 'ATMEGA328P-PU', 10, 'rgba(220,220,220,.75)', peso=600)
                 + silk(20, 18, '1926 &nbsp;MICROCHIP', 6.5, 'rgba(200,200,200,.5)', peso=500))
    d.append(cx(128, 122, 0, 136, 5, 5, PINOS_DIP))
    d.append(cx(128, 157, 0, 136, 5, 5, PINOS_DIP))
    d.append(cx(126, 126, 2, 140, 32, 11, '#1b1b1d', chip_topo, '#101012'))
    # ATmega16U2, ressonador, botão reset, capacitores
    d.append(cx(60, 70, 0, 30, 30, 3, '#1b1b1d', '', '#0f0f10'))
    d.append(cx(98, 98, 0, 22, 9, 7, '#c3c8cd', '', '#8d949b'))
    d.append(cx(14, 4, 0, 22, 22, 7, '#cfd3d7', cil(11, 11, 0, 6, 4, '#b91c1c', '#ef4444'), '#9ca3af'))
    d.append(cil(48, 122, 0, 9, 24, '#1e293b', 'radial-gradient(circle,#e5e7eb 0 3px,#9ca3af 4px)'))
    d.append(cil(70, 132, 0, 9, 24, '#1e293b', 'radial-gradient(circle,#e5e7eb 0 3px,#9ca3af 4px)'))
    # LEDs SMD: L (pino 13), TX, RX, ON
    d.append(cx(150, 44, 0, 8, 5, 2, '#fbbf24' if led_l else '#7c5a10'))
    if led_l: d.append(brilho(154, 46, 18, 'rgba(251,191,36,.95)'))
    d.append(silk(146, 50, 'L', 7))
    d.append(cx(150, 58, 0, 8, 5, 2, '#fde68a')); d.append(silk(161, 56, 'TX', 6))
    d.append(cx(150, 66, 0, 8, 5, 2, '#78350f')); d.append(silk(161, 64, 'RX', 6))
    d.append(cx(236, 158, 0, 8, 5, 2, '#22c55e')); d.append(brilho(240, 160, 16, 'rgba(34,197,94,.9)')); d.append(silk(234, 150, 'ON', 7))
    # furos de fixação
    for (fx, fy) in [(14, 190), (262, 4), (262, 190), (96, 186)]:
        d.append(f'<div style="position:absolute;left:{fx}px;top:{fy}px;width:10px;height:10px;border-radius:50%;background:#062a2d;border:2px solid #d6c27a"></div>')
    return cx(x, y, 0, 276, 212, 5, 'linear-gradient(160deg,#0f8f9c,#0a6f79)', ''.join(d), '#085a62')

def protoboard(x, y, pecas=''):
    t = []
    for yy, cor in [(9, '#dc2626'), (25, '#2563eb'), (171, '#2563eb'), (187, '#dc2626')]:
        t.append(f'<div style="position:absolute;left:18px;right:18px;top:{yy}px;height:2px;background:{cor};opacity:.8"></div>')
    t.append('<div class="pb-furos" style="position:absolute;left:18px;right:18px;top:11px;height:14px"></div>')
    t.append('<div class="pb-furos" style="position:absolute;left:18px;right:18px;top:173px;height:14px"></div>')
    t.append('<div class="pb-furos" style="position:absolute;left:18px;right:18px;top:38px;height:58px"></div>')
    t.append('<div class="pb-furos" style="position:absolute;left:18px;right:18px;top:106px;height:58px"></div>')
    t.append('<div style="position:absolute;left:10px;right:10px;top:97px;height:8px;background:linear-gradient(#bdb7aa,#d6d1c5);border-radius:3px"></div>')
    t.append(silk(6, 6, '+', 11, '#dc2626')); t.append(silk(6, 20, '−', 11, '#2563eb'))
    for i, l in enumerate('jihgf'): t.append(silk(6, 40 + i * 11.6, l, 7, '#6b665c'))
    for i, l in enumerate('edcba'): t.append(silk(6, 108 + i * 11.6, l, 7, '#6b665c'))
    for i in range(1, 41, 5): t.append(silk(16 + (i - 1) * 14, 30, str(i), 6.5, '#6b665c'))
    return cx(x, y, 0, 600, 200, 16, '#ece8de', ''.join(t) + pecas, '#cdc7bb')

def led(x, y, cor, aceso, rot=''):
    topo = f'radial-gradient(circle at 40% 35%,#fff 0 2px,{cor} 5px,{cor}cc 9px)'
    s = cil(x, y, 0, 9, 24, cor + ('ee' if aceso else '88'), topo)
    s += cil(x, y, 0, 11, 3, cor + 'aa')
    if aceso: s += brilho(x, y, 46, cor + 'cc', 26)
    return s

def resistor(x, y, bandas=('#c0392b', '#c0392b', '#7b3f00', '#c9a227')):
    b1, b2, b3, b4 = bandas
    g = (f'linear-gradient(90deg,#d8c08f 0 8px,{b1} 8px 13px,#d8c08f 13px 17px,{b2} 17px 22px,#d8c08f 22px 26px,'
         f'{b3} 26px 31px,#d8c08f 31px 38px,{b4} 38px 42px,#d8c08f 42px)')
    return cx(x - 14, y + 5, 0, 78, 2, 2, '#c4c7cc') + cx(x, y, 2, 50, 12, 10, g, '', None)

def botao(x, y):
    return cx(x, y, 0, 26, 26, 8, '#2b2b2b', cil(13, 13, 0, 7, 5, '#111', '#1f1f1f'), '#151515')

def capacitor(x, y):
    return cil(x, y, 0, 11, 30, '#1e3a8a', 'radial-gradient(circle,#e5e7eb 0 3px,#94a3b8 4px)')

def pot(x, y):
    return cx(x - 18, y - 18, 0, 36, 36, 10, '#1d4ed8', cil(18, 18, 0, 8, 14, '#f1f5f9', '#e2e8f0'), '#173ea6')

def servo(x, y, ang=40):
    horn = cx(10, 18, 9, 66, 10, 4, '#f4f4f5', '', '#d4d4d8', t=f'rotateZ({ang}deg)', extra='transform-origin:14px 5px')
    topo = (silk(48, 30, 'SG90', 10) + silk(48, 6, 'TowerPro', 7, 'rgba(255,255,255,.6)')
            + cil(24, 23, 0, 11, 9, '#f4f4f5', '#e4e4e7') + horn)
    corpo = cx(x, y, 0, 92, 46, 64, '#2563eb', topo, '#1e40af')
    abas = cx(x - 16, y, 44, 124, 46, 4, '#2563eb', '', '#1e40af')
    return corpo + abas

def ultrassom(x, y):
    malha = 'radial-gradient(circle,#4b5563 0 1px,transparent 1.4px) 0 0/5px 5px,radial-gradient(circle,#e5e7eb,#9ca3af)'
    t = (cil(40, 40, 0, 30, 26, '#c7ccd2', malha) + cil(140, 40, 0, 30, 26, '#c7ccd2', malha)
         + cx(80, 30, 0, 20, 10, 6, '#d1d5db') + silk(74, 6, 'HC-SR04', 8) + silk(64, 64, 'VCC TRIG ECHO GND', 6.5))
    return cx(x, y, 0, 180, 82, 4, '#1663c7', t, '#0f4a96')

def oled(x, y, linhas=('S3D · RODANDO', 'dist: 41,7 cm', 'servo: 92°')):
    tx = ''.join(f'<div style="color:#7dd3fc;font:600 10px Consolas,monospace;text-shadow:0 0 6px #38bdf8">{l}</div>' for l in linhas)
    tela = f'<div style="position:absolute;left:6px;top:18px;width:96px;height:70px;background:#020617;padding:8px 6px">{tx}</div>'
    return cx(x, y, 0, 108, 104, 4, '#1d3b8f', tela + silk(8, 4, 'GND VCC SCL SDA', 6.5) + silk(30, 92, '0x3C', 6.5), '#152c6b')

def nano(x, y):
    t = (cx(40, 8, 0, 34, 20, 7, '#18181b') + silk(8, 2, 'NANO', 8) + cx(-14, 10, 0, 20, 16, 10, '#d4d9df'))
    return cx(x, y, 0, 120, 44, 4, '#0f8f9c', t, '#085a62')

def l298n(x, y):
    aletas = 'repeating-linear-gradient(90deg,#111 0 4px,#3f3f46 4px 7px)'
    return cx(x, y, 0, 88, 88, 4, '#b91c1c', cx(24, 10, 0, 40, 58, 40, aletas, '', '#18181b') + silk(10, 74, 'L298N', 8), '#7f1d1d')

def bateria(x, y):
    p = cil(0, 0, 0, 0, 0, '#000')  # marcador vazio (não usado)
    return cx(x, y, 0, 84, 50, 24, '#18181b', cx(6, 6, 0, 72, 17, 2, 'linear-gradient(90deg,#15803d,#22c55e 80%,#d4d4d8 80%)') + cx(6, 27, 0, 72, 17, 2, 'linear-gradient(90deg,#15803d,#22c55e 80%,#d4d4d8 80%)') + silk(10, 2, '2× 18650 · 7,4 V', 6), '#09090b')

def roda(x, y, lado=1):
    cubo = 'radial-gradient(circle,#27272a 0 5px,#facc15 6px 18px,#eab308 19px 22px,#18181b 23px 34px,#0a0a0a 35px)'
    rot = 'rotateY(90deg)' if lado > 0 else 'rotateY(-90deg)'
    return cil(x, y, 44, 44, 24, '#141414', cubo, t=rot,
               extra='')
