# -*- coding: utf-8 -*-
"""ASTRAL · motor de efemérides PRÓPRIO, 100% offline (sem biblioteca de fora, sem internet).
V2 (Claude, 19/11/2026): planetas pela teoria VSOP87D truncada e Plutão por Meeus cap. 37 (tabelas no arquivo LOCAL
efem_tabelas.json, montado uma vez por ferramentas/construir_efem.py); Lua por Meeus cap. 47 (longitude, latitude e distância);
Nodo Norte VERDADEIRO = nodo osculante (como Swiss Ephemeris/astro.com); Lilith média projetada na eclíptica
(como Swiss Ephemeris). Fuso e horário de verão pela tabela LOCAL fusos_brasil.json (tzdb, pacote tzdata 2026.6).

Precisão medida contra a Swiss Ephemeris 2.10 em 300 datas de 1900 a 2050 (ver _TESTES_CLAUDE_19NOV):
Sol, planetas e Plutão: até 6" (0,002°); Lua: até 15" (0,004°); nodo verdadeiro: até 57" (0,016°); Lilith média: até 1";
casas: até 0,3". Fora de 1800-2200 os planetas voltam para os elementos de Standish (~0,1°) e o programa avisa.
Casas: Placidus, Igual e Signo Inteiro. Lua fora de curso: cálculo com o céu andando (lua_fora_de_curso)."""
import datetime
import json
import math
import os

AQUI = os.path.dirname(os.path.abspath(__file__))

SIGNOS = [("Áries", "♈", "fogo", "cardinal"), ("Touro", "♉", "terra", "fixo"), ("Gêmeos", "♊", "ar", "mutável"),
          ("Câncer", "♋", "água", "cardinal"), ("Leão", "♌", "fogo", "fixo"), ("Virgem", "♍", "terra", "mutável"),
          ("Libra", "♎", "ar", "cardinal"), ("Escorpião", "♏", "água", "fixo"), ("Sagitário", "♐", "fogo", "mutável"),
          ("Capricórnio", "♑", "terra", "cardinal"), ("Aquário", "♒", "ar", "fixo"), ("Peixes", "♓", "água", "mutável")]

# id, nome, glifo
CORPOS = [("sol", "Sol", "☉"), ("lua", "Lua", "☽"), ("mer", "Mercúrio", "☿"), ("ven", "Vênus", "♀"), ("mar", "Marte", "♂"),
          ("jup", "Júpiter", "♃"), ("sat", "Saturno", "♄"), ("ura", "Urano", "♅"), ("net", "Netuno", "♆"), ("plu", "Plutão", "♇"),
          ("nod", "Nodo Norte", "☊"), ("lil", "Lilith", "⚸")]

# Standish (JPL) 1800-2050: a, da, e, de, I, dI, L, dL, peri, dperi, node, dnode (por século) — só reserva fora de 1800-2200
EL = {
    "mer": (0.38709927, 0.00000037, 0.20563593, 0.00001906, 7.00497902, -0.00594749, 252.25032350, 149472.67411175, 77.45779628, 0.16047689, 48.33076593, -0.12534081),
    "ven": (0.72333566, 0.00000390, 0.00677672, -0.00004107, 3.39467605, -0.00078890, 181.97909950, 58517.81538729, 131.60246718, 0.00268329, 76.67984255, -0.27769418),
    "ter": (1.00000261, 0.00000562, 0.01671123, -0.00004392, -0.00001531, -0.01294668, 100.46457166, 35999.37244981, 102.93768193, 0.32327364, 0.0, 0.0),
    "mar": (1.52371034, 0.00001847, 0.09339410, 0.00007882, 1.84969142, -0.00813131, -4.55343205, 19140.30268499, -23.94362959, 0.44441088, 49.55953891, -0.29257343),
    "jup": (5.20288700, -0.00011607, 0.04838624, -0.00013253, 1.30439695, -0.00183714, 34.39644051, 3034.74612775, 14.72847983, 0.21252668, 100.47390909, 0.20469106),
    "sat": (9.53667594, -0.00125060, 0.05386179, -0.00050991, 2.48599187, 0.00193609, 49.95424423, 1222.49362201, 92.59887831, -0.41897216, 113.66242448, -0.28867794),
    "ura": (19.18916464, -0.00196176, 0.04725744, -0.00004397, 0.77263783, -0.00242939, 313.23810451, 428.48202785, 170.95427630, 0.40805281, 74.01692503, 0.04240589),
    "net": (30.06992276, 0.00026291, 0.00859048, 0.00005105, 1.77004347, 0.00035372, -55.12002969, 218.45945325, 44.96476227, -0.32241464, 131.78422574, -0.00508664),
    "plu": (39.48211675, -0.00031596, 0.24882730, 0.00005170, 17.14001206, 0.00004818, 238.92903833, 145.20780515, 224.06891629, -0.04062942, 110.30393684, -0.01183482),
}

# Lua (longitude, 60 termos) mantida para o crítico do exemplo 47.a de Meeus
LUA_TERMOS = [
    (0, 0, 1, 0, 6288774), (2, 0, -1, 0, 1274027), (2, 0, 0, 0, 658314), (0, 0, 2, 0, 213618), (0, 1, 0, 0, -185116),
    (0, 0, 0, 2, -114332), (2, 0, -2, 0, 58793), (2, -1, -1, 0, 57066), (2, 0, 1, 0, 53322), (2, -1, 0, 0, 45758),
    (0, 1, -1, 0, -40923), (1, 0, 0, 0, -34720), (0, 1, 1, 0, -30383), (2, 0, 0, -2, 15327), (0, 0, 1, 2, -12528),
    (0, 0, 1, -2, 10980), (4, 0, -1, 0, 10675), (0, 0, 3, 0, 10034), (4, 0, -2, 0, 8548), (2, 1, -1, 0, -7888),
    (2, 1, 0, 0, -6766), (1, 0, -1, 0, -5163), (1, 1, 0, 0, 4987), (2, -1, 1, 0, 4036), (2, 0, 2, 0, 3994),
    (4, 0, 0, 0, 3861), (2, 0, -3, 0, 3665), (0, 1, -2, 0, -2689), (2, 0, -1, 2, -2602), (2, -1, -2, 0, 2390),
    (1, 0, 1, 0, -2348), (2, -2, 0, 0, 2236), (0, 1, 2, 0, -2120), (0, 2, 0, 0, -2069), (2, -2, -1, 0, 2048),
    (2, 0, 1, -2, -1773), (2, 0, 0, 2, -1595), (4, -1, -1, 0, 1215), (0, 0, 2, 2, -1110), (3, 0, -1, 0, -892),
    (2, 1, 1, 0, -810), (4, -1, -2, 0, 759), (0, 2, -1, 0, -713), (2, 2, -1, 0, -700), (2, 1, -2, 0, 691),
    (2, -1, 0, -2, 596), (4, 0, 1, 0, 549), (0, 0, 4, 0, 537), (4, -1, 0, 0, 520), (1, 0, -2, 0, -487),
    (2, 1, 0, -2, -399), (0, 0, 2, -2, -381), (1, 1, 1, 0, 351), (3, 0, -2, 0, -340), (4, 0, -3, 0, 330),
    (2, -1, 2, 0, 327), (0, 2, 1, 0, -323), (1, 1, -1, 0, 299), (2, 0, 3, 0, 294)]

# ΔT (segundos): Espenak-Meeus/IERS, de 10 em 10 anos (1800-2020) + projeção
_DT = [(1800, 13.7), (1810, 12.5), (1820, 11.9), (1830, 7.1), (1840, 5.4), (1850, 6.8), (1860, 7.7), (1870, 1.6), (1880, -5.4),
       (1890, -5.9), (1900, -2.7), (1910, 10.5), (1920, 21.2), (1930, 24.0), (1940, 24.3), (1950, 29.1), (1960, 33.2), (1970, 40.2),
       (1980, 50.5), (1990, 56.9), (2000, 63.8), (2010, 66.1), (2020, 69.4), (2030, 71.0), (2050, 75.0), (2100, 93.0)]

_TAB = None


def _tabelas():
    global _TAB
    if _TAB is None:
        with open(os.path.join(AQUI, "efem_tabelas.json"), encoding="utf-8") as f:
            _TAB = json.load(f)
    return _TAB


def n360(x):
    return x % 360.0


def sin_d(x):
    return math.sin(math.radians(x))


def cos_d(x):
    return math.cos(math.radians(x))


def juliano(ano, mes, dia):
    """V5 (21/11): datas antes de 15/10/1582 estão no calendário JULIANO (como na Swiss Ephemeris e nos registros da época)."""
    return (ano, mes, dia) < (1582, 10, 15)


def jd_de(ano, mes, dia, hora_dec_ut):
    """Dia juliano para a data em UT, hora decimal. Gregoriano a partir de 15/10/1582; juliano antes (V5, 21/11)."""
    y, m = ano, mes
    if m <= 2:
        y -= 1
        m += 12
    a = y // 100
    b = 0 if juliano(ano, mes, dia) else 2 - a + a // 4
    return math.floor(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + dia + b - 1524.5 + hora_dec_ut / 24.0


def _dt_parabola(y):
    u = (y - 1820) / 100.0
    return -20 + 32 * u * u


def delta_t(ano_dec):
    """ΔT = TT − UT em segundos. 1800-2100: tabela; fora disso, polinômios de Espenak & Meeus (NASA, 2006).
    V5 (21/11): antes ficava travado em 13,7 s antes de 1800 (em 1500 o certo é ~290 s: a Lua errava ~0,05°)."""
    t = _DT
    y = ano_dec
    if y < t[0][0]:
        if y < -500:
            return _dt_parabola(y)
        if y < 500:
            u = y / 100.0
            return 10583.6 - 1014.41 * u + 33.78311 * u ** 2 - 5.952053 * u ** 3 - 0.1798452 * u ** 4 + 0.022174192 * u ** 5 + 0.0090316521 * u ** 6
        if y < 1600:
            u = (y - 1000) / 100.0
            return 1574.2 - 556.01 * u + 71.23472 * u ** 2 + 0.319781 * u ** 3 - 0.8503463 * u ** 4 - 0.005050998 * u ** 5 + 0.0083572073 * u ** 6
        if y < 1700:
            x = y - 1600
            return 120 - 0.9808 * x - 0.01532 * x ** 2 + x ** 3 / 7129.0
        x = y - 1700
        return 8.83 + 0.1603 * x - 0.0059285 * x ** 2 + 0.00013336 * x ** 3 - x ** 4 / 1174000.0
    for (a0, v0), (a1, v1) in zip(t, t[1:]):
        if y <= a1:
            return v0 + (v1 - v0) * (y - a0) / (a1 - a0)
    return t[-1][1] + _dt_parabola(y) - _dt_parabola(t[-1][0])   # depois de 2100: continua a curva longa, sem salto


def jd_tt(jd_ut):
    ano = 2000.0 + (jd_ut - 2451545.0) / 365.25
    return jd_ut + delta_t(ano) / 86400.0


# ---------------------------------------------------------------- reserva: Kepler (Standish)
def _kepler(M_deg, e):
    M = math.radians(((M_deg + 180) % 360) - 180)
    E = M + e * math.sin(M)
    for _ in range(30):
        d = (E - e * math.sin(E) - M) / (1 - e * math.cos(E))
        E -= d
        if abs(d) < 1e-12:
            break
    return E


def _helio(chave, T):
    a0, da, e0, de, i0, di, L0, dL, p0, dp, n0, dn = EL[chave]
    a, e, I, L, peri, nodo = a0 + da * T, e0 + de * T, i0 + di * T, L0 + dL * T, p0 + dp * T, n0 + dn * T
    w = peri - nodo
    E = _kepler(L - peri, e)
    xp, yp = a * (math.cos(E) - e), a * math.sqrt(1 - e * e) * math.sin(E)
    cw, sw, cn, sn, ci, si = cos_d(w), sin_d(w), cos_d(nodo), sin_d(nodo), cos_d(I), sin_d(I)
    x = (cw * cn - sw * sn * ci) * xp + (-sw * cn - cw * sn * ci) * yp
    y = (cw * sn + sw * cn * ci) * xp + (-sw * sn + cw * cn * ci) * yp
    z = sw * si * xp + cw * si * yp
    return x, y, z


def _prec(T):
    return (5028.796195 * T + 1.1054348 * T * T) / 3600.0


# ---------------------------------------------------------------- nutação e obliquidade
def _nutacao(T):
    om = 125.04452 - 1934.136261 * T
    ls = 280.4665 + 36000.7698 * T
    lm = 218.3165 + 481267.8813 * T
    dpsi = (-17.20 * sin_d(om) - 1.32 * sin_d(2 * ls) - 0.23 * sin_d(2 * lm) + 0.21 * sin_d(2 * om)) / 3600.0
    deps = (9.20 * cos_d(om) + 0.57 * cos_d(2 * ls) + 0.10 * cos_d(2 * lm) - 0.09 * cos_d(2 * om)) / 3600.0
    return dpsi, deps


def obliquidade(T):
    return 23.0 + 26.0 / 60 + 21.448 / 3600 - (46.8150 * T + 0.00059 * T * T - 0.001813 * T ** 3) / 3600.0


# ---------------------------------------------------------------- VSOP87D (eclíptica e equinócio da data)
def _vsop(chave, tau):
    """(L, B em radianos, R em UA) heliocêntricos; tau em milênios julianos (TT) desde J2000."""
    s = _tabelas()["vsop"][chave]
    res = []
    for nome in ("L", "B", "R"):
        tot, tn = 0.0, 1.0
        for serie in s[nome]:
            soma = 0.0
            for a, b, c in serie:
                soma += a * math.cos(b + c * tau)
            tot += soma * tn
            tn *= tau
        res.append(tot)
    return res[0] % (2 * math.pi), res[1], res[2]


def _xyz(L, B, R):
    return R * math.cos(B) * math.cos(L), R * math.cos(B) * math.sin(L), R * math.sin(B)


def _plutao_j2000(T):
    """Meeus cap. 37 (válido 1885-2099): l, b (graus, eclíptica J2000), r (UA)."""
    p = _tabelas()["plutao"]
    J, S, P = 34.35 + 3034.9057 * T, 50.08 + 1222.1138 * T, 238.96 + 144.96 * T
    cl = cb = cr = 0.0
    for (i, j, k), (al, bl), (ab, bb), (ar, br) in zip(p["arg"], p["lon"], p["lat"], p["rad"]):
        a = math.radians(i * J + j * S + k * P)
        sa, ca = math.sin(a), math.cos(a)
        cl += al * sa + bl * ca
        cb += ab * sa + bb * ca
        cr += ar * sa + br * ca
    return 238.958116 + 144.96 * T + cl / 1e6, -3.908239 + cb / 1e6, 40.7241346 + cr / 1e7


def _ok_vsop(T):
    # V5 (21/11): era 1800-2200. Conferido com a Swiss em 1000, 1500 e 1700: VSOP erra até 28" (Netuno); o Kepler de reserva errava 2,6° (Saturno, 1500)
    return -10.0 <= T <= 2.0         # 1000-2200


def _ok_plutao(T):
    return -1.15 <= T <= 0.99        # 1885-2099


def _sol_vsop(T, jd_tt_):
    tau = T / 10.0
    L, B, R = _vsop("ter", tau)
    lam = math.degrees(L) + 180.0
    beta = -math.degrees(B)
    lam += -0.09033 / 3600.0                                   # FK5
    dpsi, _ = _nutacao(T)
    lam += dpsi - 20.4898 / 3600.0 / R                         # nutação + aberração
    return n360(lam), beta, R


def _planeta_vsop(cid, T):
    tau = T / 10.0
    Le, Be, Re = _vsop("ter", tau)
    xe, ye, ze = _xyz(Le, Be, Re)
    tau_luz = 0.0
    for _ in range(3):
        t2 = tau - tau_luz / 365250.0
        if cid == "plu":
            l, b, r = _plutao_j2000(t2 * 10.0)
            l += _prec(t2 * 10.0)                              # J2000 → equinócio da data (aprox. em longitude)
            x, y, z = _xyz(math.radians(l), math.radians(b), r)
        else:
            x, y, z = _xyz(*_vsop(cid, t2))
        dx, dy, dz = x - xe, y - ye, z - ze
        dist = math.sqrt(dx * dx + dy * dy + dz * dz)
        tau_luz = 0.0057755183 * dist                         # dias
    lam = math.degrees(math.atan2(dy, dx))
    beta = math.degrees(math.atan2(dz, math.sqrt(dx * dx + dy * dy)))
    lam += -0.09033 / 3600.0
    # aberração anual (Meeus 23.2)
    sol = n360(math.degrees(Le) + 180.0)
    e = 0.016708634 - 0.000042037 * T
    pi_ = 102.93735 + 1.71946 * T
    k = 20.49552 / 3600.0
    cb = max(1e-9, cos_d(beta))
    lam += (-k * cos_d(sol - lam) + e * k * cos_d(pi_ - lam)) / cb
    dpsi, _ = _nutacao(T)
    return n360(lam + dpsi), beta, dist


# ---------------------------------------------------------------- Lua (Meeus cap. 47 completo)
def _lua_args(T):
    Lm = n360(218.3164477 + 481267.88123421 * T - 0.0015786 * T * T + T ** 3 / 538841 - T ** 4 / 65194000)
    D = n360(297.8501921 + 445267.1114034 * T - 0.0018819 * T * T + T ** 3 / 545868 - T ** 4 / 113065000)
    M = n360(357.5291092 + 35999.0502909 * T - 0.0001536 * T * T + T ** 3 / 24490000)
    Mm = n360(134.9633964 + 477198.8675055 * T + 0.0087414 * T * T + T ** 3 / 69699 - T ** 4 / 14712000)
    F = n360(93.2720950 + 483202.0175233 * T - 0.0036539 * T * T - T ** 3 / 3526000 + T ** 4 / 863310000)
    return Lm, D, M, Mm, F


def _lua_lon(T):
    """Longitude geométrica (sem nutação) — versão de 60 termos (exemplo 47.a de Meeus)."""
    Lm, D, M, Mm, F = _lua_args(T)
    E = 1 - 0.002516 * T - 0.0000074 * T * T
    s = 0.0
    for d, m, mm, f, c in LUA_TERMOS:
        s += c * (E ** abs(m)) * sin_d(d * D + m * M + mm * Mm + f * F)
    A1, A2 = 119.75 + 131.849 * T, 53.09 + 479264.290 * T
    s += 3958 * sin_d(A1) + 1962 * sin_d(Lm - F) + 318 * sin_d(A2)
    return n360(Lm + s / 1e6)


def _lua_pos(T):
    """(longitude geométrica, latitude, distância km) da Lua — Meeus cap. 47 (tabelas 47.A e 47.B)."""
    tb = _tabelas()
    Lm, D, M, Mm, F = _lua_args(T)
    E = 1 - 0.002516 * T - 0.0000074 * T * T
    sl = sr = sb = 0.0
    for d, m, mm, f, cl, cr in tb["lua_lr"]:
        arg = math.radians(d * D + m * M + mm * Mm + f * F)
        fe = E ** abs(m)
        sl += cl * fe * math.sin(arg)
        sr += cr * fe * math.cos(arg)
    for d, m, mm, f, cb in tb["lua_b"]:
        sb += cb * (E ** abs(m)) * math.sin(math.radians(d * D + m * M + mm * Mm + f * F))
    A1, A2, A3 = 119.75 + 131.849 * T, 53.09 + 479264.290 * T, 313.45 + 481266.484 * T
    sl += 3958 * sin_d(A1) + 1962 * sin_d(Lm - F) + 318 * sin_d(A2)
    sb += (-2235 * sin_d(Lm) + 382 * sin_d(A3) + 175 * sin_d(A1 - F) + 175 * sin_d(A1 + F) + 127 * sin_d(Lm - Mm) - 115 * sin_d(Lm + Mm))
    return n360(Lm + sl / 1e6), sb / 1e6, 385000.56 + sr / 1000.0


def _lua_xyz(T):
    l, b, r = _lua_pos(T)
    return _xyz(math.radians(l), math.radians(b), r)


def _nodo_verdadeiro(T):
    """Nodo osculante: plano instantâneo da órbita da Lua (r × v), eclíptica da data."""
    h = 0.02 / 36525.0       # meia hora
    x0, y0, z0 = _lua_xyz(T)
    x1, y1, z1 = _lua_xyz(T - h)
    x2, y2, z2 = _lua_xyz(T + h)
    vx, vy, vz = x2 - x1, y2 - y1, z2 - z1
    hx, hy = y0 * vz - z0 * vy, z0 * vx - x0 * vz
    return n360(math.degrees(math.atan2(hx, -hy)))


def _lilith_media(T):
    """Apogeu médio da Lua (Meeus 47) projetado do plano da órbita para a eclíptica (como a Swiss Ephemeris)."""
    apo = n360(83.3532465 + 4069.0137287 * T - 0.0103200 * T * T - T ** 3 / 80053 + T ** 4 / 18999000 + 180.0)
    om = n360(125.0445479 - 1934.1362891 * T + 0.0020754 * T * T + T ** 3 / 467441 - T ** 4 / 60616000)
    i = 5.1453964
    u = apo - om
    return n360(om + math.degrees(math.atan2(sin_d(u) * cos_d(i), cos_d(u))))


def _lon_corpo(cid, jd_tt_):
    """Longitude eclíptica aparente (graus, equinócio da data) de um corpo."""
    T = (jd_tt_ - 2451545.0) / 36525.0
    dpsi, _ = _nutacao(T)
    if cid == "lua":
        return n360(_lua_pos(T)[0] + dpsi)
    if cid == "nod":
        return n360(_nodo_verdadeiro(T) + dpsi)
    if cid == "lil":
        return n360(_lilith_media(T) + dpsi)
    if _ok_vsop(T):
        if cid == "sol":
            return _sol_vsop(T, jd_tt_)[0]
        if cid != "plu" or _ok_plutao(T):
            return _planeta_vsop(cid, T)[0]
    # reserva (fora de 1800-2200, ou Plutão fora de 1885-2099): Kepler/Standish
    xe, ye, ze = _helio("ter", T)
    if cid == "sol":
        return n360(math.degrees(math.atan2(-ye, -xe)) + _prec(T) + dpsi - 0.00569)
    x, y, z = _helio(cid, T)
    dist = math.sqrt((x - xe) ** 2 + (y - ye) ** 2 + (z - ze) ** 2)
    x, y, z = _helio(cid, T - (dist * 0.0057755183) / 36525.0)
    return n360(math.degrees(math.atan2(y - ye, x - xe)) + _prec(T) + dpsi - 0.0057)


def precisao_aviso(jd_ut):
    T = (jd_ut - 2451545.0) / 36525.0
    if not _ok_vsop(T):
        return "data fora de 1000-2200: planetas lentos podem errar 1° ou mais (cálculo de reserva)"
    if not _ok_plutao(T):
        return "data fora de 1885-2099: Plutão com precisão reduzida (até ~0,1° em 1850, ~0,3° em 1500)"
    return ""


def _posicoes_sem_cache(jd_ut):
    """{id: (lon, velocidade_graus_por_dia)}"""
    jt = jd_tt(jd_ut)
    out = {}
    for cid, _, _ in CORPOS:
        a = _lon_corpo(cid, jt - 0.025)
        b = _lon_corpo(cid, jt + 0.025)
        l0 = _lon_corpo(cid, jt)
        out[cid] = (l0, (((b - a + 180) % 360) - 180) / 0.05)
    return out


def tempo_sideral(jd_ut, lon_leste):
    T = (jd_ut - 2451545.0) / 36525.0
    g = 280.46061837 + 360.98564736629 * (jd_ut - 2451545.0) + 0.000387933 * T * T - T ** 3 / 38710000.0
    dpsi, deps = _nutacao(T)
    eps = obliquidade(T) + deps
    g += dpsi * cos_d(eps)
    return n360(g + lon_leste)


def _ra_para_lon(ra, eps):
    return n360(math.degrees(math.atan2(sin_d(ra), cos_d(ra) * cos_d(eps))))


def _casas_sem_cache(jd_ut, lat, lon_leste, sistema="placidus"):
    T = (jd_ut - 2451545.0) / 36525.0
    _, deps = _nutacao(T)
    eps = obliquidade(T) + deps
    ramc = tempo_sideral(jd_ut, lon_leste)
    mc = _ra_para_lon(ramc, eps)
    if (mc - ramc + 180) % 360 - 180 > 90 or (mc - ramc + 180) % 360 - 180 < -90:
        mc = n360(mc + 180)
    asc = n360(math.degrees(math.atan2(cos_d(ramc), -(sin_d(ramc) * cos_d(eps) + math.tan(math.radians(lat)) * sin_d(eps)))))
    if ((asc - mc) % 360) > 180:
        asc = n360(asc + 180)
    aviso = ""
    if sistema == "signo":
        base = math.floor(asc / 30) * 30.0
        return {"asc": asc, "mc": mc, "cuspides": [n360(base + 30 * i) for i in range(12)], "sistema": "signo inteiro", "aviso": aviso}
    if sistema == "igual" or abs(lat) > 66.0:
        if sistema == "placidus":
            aviso = "latitude acima de 66°: Placidus não existe, usei casas iguais"
        return {"asc": asc, "mc": mc, "cuspides": [n360(asc + 30 * i) for i in range(12)], "sistema": "igual", "aviso": aviso}
    phi = math.radians(lat)

    def cuspide(frac_dir):  # +1/3, +2/3 (casas 11 e 12) ou -1/3, -2/3 (casas 9 e 8)
        R = ramc + frac_dir * 90
        lam = _ra_para_lon(R, eps)
        for _ in range(60):
            dec = math.asin(sin_d(eps) * sin_d(lam))
            arg = max(-1.0, min(1.0, -math.tan(phi) * math.tan(dec)))
            H = math.degrees(math.acos(arg))
            ln = _ra_para_lon(ramc + frac_dir * H, eps)
            if abs(((ln - lam + 180) % 360) - 180) < 1e-9:
                lam = ln
                break
            lam = ln
        return lam

    c11, c12, c9, c8 = cuspide(1 / 3), cuspide(2 / 3), cuspide(-1 / 3), cuspide(-2 / 3)
    c = [asc, n360(c8 + 180), n360(c9 + 180), n360(mc + 180), n360(c11 + 180), n360(c12 + 180),
         n360(asc + 180), c8, c9, mc, c11, c12]
    return {"asc": asc, "mc": mc, "cuspides": c, "sistema": "placidus", "aviso": aviso}


def signo_idx(lon):
    return int(n360(lon) // 30)


def casa_de(lon, cuspides):
    for i in range(12):
        a, b = cuspides[i], cuspides[(i + 1) % 12]
        if (lon - a) % 360 < (b - a) % 360:
            return i + 1
    return 12


def fmt_grau(lon, seg=False):
    x = n360(lon) % 30
    d = int(x)
    m = int((x - d) * 60 + 1e-9)
    s = int(round(((x - d) * 60 - m) * 60))
    if s == 60:
        s, m = 0, m + 1
    if m == 60:
        m, d = 0, d + 1
    return f"{d}°{m:02d}'{s:02d}\"" if seg else f"{d}°{m:02d}'"


# ---------------------------------------------------------------- fuso e horário de verão (tabela LOCAL, tzdb)
_FUSOS = None


def _fusos():
    global _FUSOS
    if _FUSOS is None:
        with open(os.path.join(AQUI, "fusos_brasil.json"), encoding="utf-8") as f:
            _FUSOS = json.load(f)
    return _FUSOS


def _offset_utc(zona, seg_utc):
    tr = _fusos()["zonas"][zona]          # [[instante UTC em segundos desde 1970, deslocamento em segundos], ...]
    off = tr[0][1]
    for t, o in tr:
        if t <= seg_utc:
            off = o
        else:
            break
    return off


def fuso_local(zona, ano, mes, dia, hora):
    """Deslocamento (horas) da hora LOCAL dada na zona (ex.: 'America/Sao_Paulo') e um aviso se a hora for ambígua ou não existir."""
    if zona not in _fusos()["zonas"]:
        return None, f"zona {zona} não está na tabela local"
    hh = int(hora)
    mm = int(round((hora - hh) * 60))
    if mm == 60:
        hh, mm = hh + 1, 0
    base = datetime.datetime(ano, mes, dia) + datetime.timedelta(hours=hh, minutes=mm)
    loc = (base - datetime.datetime(1970, 1, 1)).total_seconds()
    cands = sorted({o for _, o in _fusos()["zonas"][zona]})
    validos = [o for o in cands if _offset_utc(zona, loc - o) == o]
    if len(validos) == 1:
        return validos[0] / 3600.0, ""
    if not validos:   # hora "pulada" na entrada do horário de verão
        o = _offset_utc(zona, loc - cands[0])
        return o / 3600.0, f"{hh:02d}:{mm:02d} não existiu nesse dia ({zona}: o relógio foi adiantado); usei {o / 3600:+.0f}"
    o = min(validos)
    return o / 3600.0, f"{hh:02d}:{mm:02d} aconteceu duas vezes nesse dia (fim do horário de verão); usei o horário padrão {o / 3600:+.0f}"


def em_hora_media_local(zona, ano, mes, dia, hora):
    """V5 (21/11): True se a data é de antes da hora oficial da zona (no Brasil, antes de 1914). Nessa época cada cidade usava
    a hora do próprio Sol (hora média local = longitude ÷ 15); a tzdb guarda só a da cidade-sede da zona (ex.: São Paulo −3h06)."""
    tr = _fusos()["zonas"].get(zona)
    if not tr or len(tr) < 2 or tr[0][1] % 900 == 0:
        return False
    loc = (datetime.datetime(ano, mes, dia) + datetime.timedelta(hours=hora) - datetime.datetime(1970, 1, 1)).total_seconds()
    return loc - tr[0][1] < tr[1][0]


def fuso_brasil(ano, mes, dia, hora, base=-3.0, usa_verao=True, zona="America/Sao_Paulo"):
    """Fuso de Brasília (zona America/Sao_Paulo: SP, RJ, MG, ES, GO, DF, PR, SC, RS) com TODO o histórico de horário de verão
    (1931-2019), pela tabela local da tzdb. usa_verao=False devolve só o fuso padrão."""
    if not usa_verao:
        return base, ""
    f, aviso = fuso_local(zona, ano, mes, dia, hora)
    if f is None:
        return base, aviso
    return f, aviso


# ---------------------------------------------------------------- Lua fora de curso (cálculo de verdade, com o céu andando)
VOC_PLANETAS = ("sol", "mer", "ven", "mar", "jup", "sat", "ura", "net", "plu")   # modernos, como Cafe Astrology
VOC_ANGULOS = (0, 60, 90, 120, 180)
_VOC_CACHE = {}


def _lua_tt(jt):
    return _lon_corpo("lua", jt)


def _ingresso_lua(jt, sentido=1):
    """Instante (TT) em que a Lua entra no próximo signo (sentido=1) ou entrou no atual (sentido=-1)."""
    s0 = signo_idx(_lua_tt(jt))
    passo = 0.125 * sentido
    a = jt
    for _ in range(40):
        b = a + passo
        if signo_idx(_lua_tt(b)) != s0:
            break
        a = b
    for _ in range(40):          # bisseção até ~0,1 s
        m = (a + b) / 2
        if signo_idx(_lua_tt(m)) == s0:
            a = m
        else:
            b = m
    return (a + b) / 2


def _aspectos_lua(t0, t1):
    """Instantes (TT) dos aspectos exatos da Lua com os planetas entre t0 e t1: [(jt, planeta, angulo)]."""
    out = []
    n = max(2, int((t1 - t0) / (1 / 24.0)) + 1)
    passo = (t1 - t0) / n
    ts = [t0 + i * passo for i in range(n + 1)]
    lua = [_lua_tt(t) for t in ts]
    for cid in VOC_PLANETAS:
        pl = [_lon_corpo(cid, t) for t in ts]
        for ang in VOC_ANGULOS:
            for sinal in ((1, -1) if ang not in (0, 180) else (1,)):
                f = [((l - p - sinal * ang + 180) % 360) - 180 for l, p in zip(lua, pl)]
                for i in range(n):
                    if f[i] < 0 <= f[i + 1] and f[i + 1] - f[i] < 30:
                        a, b = ts[i], ts[i + 1]
                        for _ in range(30):
                            m = (a + b) / 2
                            fm = ((_lua_tt(m) - _lon_corpo(cid, m) - sinal * ang + 180) % 360) - 180
                            if fm < 0:
                                a = m
                            else:
                                b = m
                        out.append(((a + b) / 2, cid, ang))
    return sorted(out)


def lua_fora_de_curso(jd_ut):
    """{vazia, inicio_ut, fim_ut, ultimo_aspecto, proximo_signo}: a Lua fica 'fora de curso' do último aspecto exato
    (conjunção, sextil, quadratura, trígono, oposição com Sol..Plutão) até entrar no signo seguinte."""
    dt = jd_tt(jd_ut) - jd_ut
    jt = jd_ut + dt
    fim = _ingresso_lua(jt, 1)
    chave = round(fim, 3)
    if chave not in _VOC_CACHE:
        ini_signo = _ingresso_lua(fim - 0.01, -1)
        asp = _aspectos_lua(ini_signo, fim)
        ult = asp[-1] if asp else None
        _VOC_CACHE[chave] = (ult[0] if ult else ini_signo, ult)
    inicio, ult = _VOC_CACHE[chave]
    return {"vazia": inicio <= jt < fim, "inicio_ut": inicio - dt, "fim_ut": fim - dt,
            "ultimo_aspecto": (ult[1], ult[2]) if ult else None, "proximo_signo": SIGNOS[(signo_idx(_lua_tt(fim + 0.001)))][0]}


def jd_para_data(jd, fuso=0.0):
    """datetime (hora local com o deslocamento dado) a partir do dia juliano UT."""
    return datetime.datetime(2000, 1, 1, 12) + datetime.timedelta(days=jd - 2451545.0 + fuso / 24.0)


# ---------------------------------------------------------------- versão do cálculo e "fuso histórico desta data" (tela 02 do desenho)
VERSAO_EFEMERIDES = "ASTRAL V2: VSOP87D truncada + Meeus 47 (Lua) + Meeus 37 (Plutão), offline"


def versao_tzdata():
    f = _fusos().get("fonte", "")
    i = f.find("tzdata ")
    return f[i + 7:].split(")")[0] if i >= 0 else "?"


def versao_calculo():
    return {"efemerides": VERSAO_EFEMERIDES, "tzdata": versao_tzdata()}


def _fmt_off(o):
    s = "+" if o >= 0 else "−"
    o = abs(o)
    return f"UTC {s}{int(o):02d}:{int(round((o - int(o)) * 60)):02d}"


def fuso_historico_texto(zona, ano, mes, dia, hora):
    """Frase como na tela 02: 'UTC −03:00 · America/Sao_Paulo · horário de verão não vigente em 08/04/1995 (o verão 1994/95 terminou em 19/02/1995)...'"""
    if not zona or zona not in _fusos()["zonas"]:
        return ""
    off, aviso = fuso_local(zona, ano, mes, dia, hora)
    tr = _fusos()["zonas"][zona]
    loc = (datetime.datetime(ano, mes, dia) + datetime.timedelta(hours=hora) - datetime.datetime(1970, 1, 1)).total_seconds()
    utc = loc - off * 3600
    ant = [t for t in tr if t[0] <= utc]
    prox = [t for t in tr if t[0] > utc]
    padrao = min(o for _, o in tr[1:]) / 3600.0 if len(tr) > 1 else off
    # horário padrão = o menor deslocamento vigente perto da data (±1 ano)
    perto = [o for t, o in tr if abs(t - utc) < 400 * 86400] + [_offset_utc(zona, utc)]
    padrao = min(perto) / 3600.0
    def d(tr_i):          # data da mudança como o relógio mostrava ANTES dela (ex.: fim do verão à 0h de 19/02/1995)
        i = tr.index(tr_i)
        o_antes = tr[i - 1][1] if i > 0 else tr_i[1]
        return (datetime.datetime(1970, 1, 1) + datetime.timedelta(seconds=tr_i[0] + o_antes)).strftime("%d/%m/%Y")
    data_txt = f"{dia:02d}/{mes:02d}/{ano}"
    if off > padrao:
        ini = d(ant[-1]) if ant else "?"
        fim = d(prox[0]) if prox else "?"
        verao = f"horário de verão VIGENTE em {data_txt} (de {ini} a {fim})"
    else:
        ult = [t for t in ant if t[1] / 3600.0 <= padrao and tr.index(t) > 0 and tr[tr.index(t) - 1][1] / 3600.0 > padrao]
        ultimo = ult[-1] if ult else None
        verao = f"horário de verão não vigente em {data_txt}" + (f" (o último terminou em {d(ultimo)})" if ultimo and utc - ultimo[0] < 400 * 86400 else "")
    hu = (hora - off) % 24
    return (f"{_fmt_off(off)} · {zona} · {verao}. Hora universal: {int(hu):02d}:{int(round((hu - int(hu)) * 60)) % 60:02d}. "
            f"Fonte: tzdata {versao_tzdata()}, gravada junto do mapa." + (f" Atenção: {aviso}." if aviso else ""))


# ---------------------------------------------------------------- V4 (20/11): latitude eclíptica, coordenadas equatoriais e zodíaco sideral
AYAN_LAHIRI_J2000 = 23.857092     # graus; igual ao SIDM_LAHIRI da Swiss Ephemeris (ayanamsa = valor em J2000 + precessão geral)


def _lat_corpo(cid, jd_tt_):
    T = (jd_tt_ - 2451545.0) / 36525.0
    if cid == "lua":
        return _lua_pos(T)[1]
    if cid in ("nod", "lil"):
        return 0.0
    if _ok_vsop(T):
        if cid == "sol":
            return _sol_vsop(T, jd_tt_)[1]
        if cid != "plu" or _ok_plutao(T):
            return _planeta_vsop(cid, T)[1]
    return 0.0


def equatorial(cid, jd_ut):
    """(ascensão reta, declinação) em graus, equinócio e equador verdadeiros da data."""
    jt = jd_tt(jd_ut)
    T = (jt - 2451545.0) / 36525.0
    lam, beta = _lon_corpo(cid, jt), _lat_corpo(cid, jt)
    _, deps = _nutacao(T)
    eps = obliquidade(T) + deps
    ra = math.degrees(math.atan2(sin_d(lam) * cos_d(eps) - math.tan(math.radians(beta)) * sin_d(eps), cos_d(lam)))
    dec = math.degrees(math.asin(sin_d(beta) * cos_d(eps) + cos_d(beta) * sin_d(eps) * sin_d(lam)))
    return n360(ra), dec


def ayanamsa_lahiri(jd_ut):
    """Ayanamsa de Lahiri (média, sem nutação), como a Swiss Ephemeris."""
    T = (jd_tt(jd_ut) - 2451545.0) / 36525.0
    return AYAN_LAHIRI_J2000 + _prec(T)


def sideral(lon_tropical_aparente, jd_ut):
    """Longitude sideral (Lahiri) a partir da tropical aparente: tira a nutação e a ayanamsa (igual ao modo sideral da Swiss Ephemeris)."""
    T = (jd_tt(jd_ut) - 2451545.0) / 36525.0
    dpsi, _ = _nutacao(T)
    return n360(lon_tropical_aparente - dpsi - ayanamsa_lahiri(jd_ut))


# V4.1: cache limitado, com chaves exatas e resultados isolados.
from functools import lru_cache as _lru_cache
from copy import deepcopy as _deepcopy

_posicoes_cache = _lru_cache(maxsize=256)(_posicoes_sem_cache)
_casas_cache = _lru_cache(maxsize=256)(_casas_sem_cache)

def posicoes(jd_ut):
    return dict(_posicoes_cache(jd_ut))

def casas(jd_ut, lat, lon_leste, sistema="placidus"):
    return _deepcopy(_casas_cache(jd_ut, lat, lon_leste, sistema))

def limpar_cache_calculo():
    _posicoes_cache.cache_clear()
    _casas_cache.cache_clear()

def estatisticas_cache_calculo():
    return {"posicoes": _posicoes_cache.cache_info()._asdict(),
            "casas": _casas_cache.cache_info()._asdict()}
