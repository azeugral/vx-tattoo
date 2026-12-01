# -*- coding: utf-8 -*-
"""Prepara as imagens do site do VX a partir de _ref/ (rodar com python -I site/tools/prep.py na pasta VX Tattoo).
Usa _ref/limpo/<k>.png (sem a marca d'água, ver _ref/limpa.py) quando existir.
"""
import glob, json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageFilter

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REF = os.path.join(RAIZ, "_ref")
SITE = os.path.join(RAIZ, "site")
sys.path.insert(0, REF)
from obras import OBRAS, HERO  # noqa

ESR = os.path.expanduser("~/Documents/L R G Z/Ferramentas/ferramentas/realesrgan")
TMP = os.path.join(REF, "tmp"); os.makedirs(TMP, exist_ok=True)
SO = set(sys.argv[1:])  # partes: obras hero extras logo


def out(p):
    p = os.path.join(SITE, p); os.makedirs(os.path.dirname(p), exist_ok=True); return p


def x4(src, nome):
    o = os.path.join(TMP, nome + "-x4.png")
    if not os.path.exists(o):
        i = os.path.join(TMP, nome + ".png"); src.convert("RGB").save(i)
        subprocess.run([os.path.join(ESR, "realesrgan-ncnn-vulkan.exe"), "-i", i, "-o", o, "-n", "realesrgan-x4plus",
                        "-m", os.path.join(ESR, "models")], capture_output=True)
    return Image.open(o).convert("RGB")


def corta(im, ratio, cx=.5, cy=.5):
    w, h = im.size
    if w / h > ratio:
        nw = round(h * ratio); x = int(min(max(cx * w - nw / 2, 0), w - nw)); return im.crop((x, 0, x + nw, h))
    nh = round(w / ratio); y = int(min(max(cy * h - nh / 2, 0), h - nh)); return im.crop((0, y, w, y + nh))


def salva(im, path, w, q=82):
    im = im.convert("RGB")
    if im.width != w:
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    im.save(path, "WEBP", quality=q, method=6); return im


def fonte(k):
    p = os.path.join(REF, "limpo", k + ".png")
    return Image.open(p if os.path.exists(p) else glob.glob(os.path.join(REF, "ig", k + "*.jpg"))[0]).convert("RGB")


def frac(im, b):
    w, h = im.size; return im.crop((int(b[0] * w), int(b[1] * h), int(b[2] * w), int(b[3] * h)))


def cod(k):
    return k.split("_")[0] + ("_" + k.split("_")[-1] if k.count("_") >= 2 and len(k.split("_")[-1]) <= 2 else "")


def pronto(im, nome, alvo):
    """Sobe com Real-ESRGAN quando a peça é menor que o alvo."""
    return x4(im, nome) if im.width < alvo else im


# ---------- portfólio ----------
if not SO or "obras" in SO:
    dados = []
    for k, f, t, (cx, cy) in OBRAS:
        im = fonte(k)
        if k.startswith("039"):
            im = frac(im, (0, 0, .78, .9))
        im = corta(im, 4 / 5, cx, cy)
        im = pronto(im, "p" + cod(k), 1100)
        c = cod(k)
        salva(im, out(f"img/p/{c}.webp"), 720, 80)
        salva(im, out(f"img/g/{c}.webp"), 1280, 84)
        dados.append({"c": c, "f": f, "t": t})
    with open(out("js/obras.js"), "w", encoding="utf8") as fh:
        fh.write("window.OBRAS=" + json.dumps(dados, ensure_ascii=False) + ";\n")
    print("obras", len(dados))

# ---------- hero: 8 peças, 1200x1500 (desktop) e 880x1100 (celular) ----------
if not SO or "hero" in SO:
    hj = []
    for n, k, foco, z, obra, est in HERO:
        cx = dict((o[0], o[3]) for o in OBRAS).get(k, (.5, .5))
        im = corta(fonte(k), 4 / 5, *cx)
        im = pronto(im, "h" + n, 1500)
        salva(im, out(f"img/h/{n}.webp"), 1200, 84)
        salva(im, out(f"img/h/{n}-m.webp"), 880, 80)
        hj.append({"n": n, "f": list(foco), "z": z, "obra": obra, "est": est})
    with open(out("js/hero.js"), "w", encoding="utf8") as fh:
        fh.write("window.HERO=" + json.dumps(hj, ensure_ascii=False) + ";\n")
    print("hero", len(hj))

# ---------- extras ----------
if not SO or "extras" in SO:
    D = os.path.join(REF, "ig", "destaques")
    # disponíveis: o papel do desenho num quadro 4:5 com a cor da própria folha
    try:
        import cv2, onnxruntime as ort  # noqa
        from limpa import lama
    except Exception:
        lama = None
    DISP = {"1": ("04.jpg", (0, .155, 1, .69), None), "2": ("05.jpg", (0, .205, 1, .795), None),
            "3": ("06.jpg", (0, .17, 1, .9), (.63, .81, .87, .87))}
    for n, (f, b, sujo) in DISP.items():
        im = Image.open(os.path.join(D, "disponiveis", f)).convert("RGB")
        if sujo and lama:
            import cv2
            a = cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR); H, W = a.shape[:2]
            m = np.zeros((H, W), np.uint8); m[int(sujo[1] * H):int(sujo[3] * H), int(sujo[0] * W):int(sujo[2] * W)] = 255
            im = Image.fromarray(cv2.cvtColor(lama(a, m), cv2.COLOR_BGR2RGB))
        im = frac(im, b)
        bordo = np.concatenate([np.asarray(im)[:6].reshape(-1, 3), np.asarray(im)[-6:].reshape(-1, 3)])
        cor = tuple(int(v) for v in np.median(bordo, 0))
        W = im.width; H = round(W * 5 / 4)
        if im.height > H:
            im = corta(im, 4 / 5)
        tela = Image.new("RGB", (W, H), cor); tela.paste(im, (0, (H - im.height) // 2))
        tela = pronto(tela, "d" + n, 1100)
        salva(tela, out(f"img/d/{n}.webp"), 900, 84)
    # cicatrizadas (destaque, sem os adesivos do story)
    CIC = {"1": ("01.jpg", (0, .05, 1, .68), .45), "2": ("02.jpg", (0, 0, 1, .7), .45), "3": ("04.jpg", (0, .28, 1, .9), .4)}
    for n, (f, b, cy) in CIC.items():
        im = frac(Image.open(os.path.join(D, "cicatrizadas", f)).convert("RGB"), b)
        im = pronto(corta(im, 4 / 5, .5, cy), "c" + n, 1000)
        salva(im, out(f"img/cic/{n}.webp"), 900, 82)
    # coberturas: antes e depois
    COB = {"leao-antes": ("047_C_X2vJOuPXV_2", None, (.5, .5)), "leao-depois": ("047_C_X2vJOuPXV_1", None, (.5, .5)),
           "dom-antes": ("039_DEOUKPNO5BS_2", (0, 0, .78, .9), (.5, .5)), "dom-depois": ("039_DEOUKPNO5BS_1", (0, 0, .78, .9), (.5, .5))}
    for n, (k, b, c) in COB.items():
        im = fonte(k)
        if b:
            im = frac(im, b)
        im = pronto(corta(im, 4 / 5, *c), "cob" + n, 1000)
        salva(im, out(f"img/cob/{n}.webp"), 800, 82)
    # retrato e estúdio
    im = corta(Image.open(glob.glob(os.path.join(REF, "ig", "012_*_3.jpg"))[0]).convert("RGB"), 4 / 5, .52, .5)
    salva(x4(im, "sobre"), out("img/sobre.webp"), 960, 84)
    im = corta(Image.open(glob.glob(os.path.join(REF, "ig", "005_*_1.jpg"))[0]).convert("RGB"), 4 / 3, .5, .55)
    salva(im, out("img/estudio.webp"), 1200, 82)
    # og: a primeira peça do hero
    im = Image.open(out("img/h/" + HERO[0][0] + ".webp")).convert("RGB")
    og = Image.new("RGB", (1200, 630), (11, 10, 13))
    p = im.resize((404, 505), Image.LANCZOS); og.paste(p, (398, 62))
    og.save(out("img/og.jpg"), quality=86)
    print("extras ok")

# ---------- logo VX (capa dos destaques, Real-ESRGAN x4 → potrace) ----------
if not SO or "logo" in SO:
    import potrace
    ups = [np.asarray(Image.open(os.path.join(REF, "logo", f"up_{i}.png")).convert("L")).astype(np.float32) for i in (1, 3, 5)]
    g = np.mean(ups, 0)
    g = np.asarray(Image.fromarray(g.astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32)
    tinta = g < 120
    H, W = tinta.shape
    yy, xx = np.ogrid[:H, :W]
    tinta &= ((yy - H / 2) ** 2 + (xx - W / 2) ** 2) < (W * .47) ** 2  # só dentro do círculo da capa
    ys, xs = np.nonzero(tinta); x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    plist = potrace.Bitmap(~tinta).trace(turdsize=40, turnpolicy=potrace.POTRACE_TURNPOLICY_MINORITY, alphamax=1.1, opticurve=True, opttolerance=.25)

    def f(v):
        return f"{v - 0:.1f}".rstrip("0").rstrip(".")
    partes = []
    for cv in plist:
        s = cv.start_point; d = [f"M{f(s.x)} {f(s.y)}"]
        for sg in cv.segments:
            if sg.is_corner:
                d.append(f"L{f(sg.c.x)} {f(sg.c.y)}L{f(sg.end_point.x)} {f(sg.end_point.y)}")
            else:
                d.append(f"C{f(sg.c1.x)} {f(sg.c1.y)} {f(sg.c2.x)} {f(sg.c2.y)} {f(sg.end_point.x)} {f(sg.end_point.y)}")
        partes.append("".join(d) + "Z")
    path = "".join(partes); pad = 6
    vb = f"{x0 - pad} {y0 - pad} {x1 - x0 + 2 * pad} {y1 - y0 + 2 * pad}"
    for nome, cor in (("vx", "#ece8ef"), ("vx-vinho", "#5c0f1f")):
        open(out(f"img/{nome}.svg"), "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}"><path fill="{cor}" d="{path}"/></svg>')
    open(out("js/logo.js"), "w").write(f'window.LOGO={{vb:"{vb}",d:"{path}"}};\n')
    # ícones: marca clara sobre tinta
    m = Image.fromarray((tinta * 255).astype(np.uint8)).crop((x0, y0, x1, y1))
    for n, lado in (("favicon-32", 32), ("apple-touch", 180), ("icon-192", 192)):
        big = 512; ic = Image.new("RGB", (big, big), (11, 10, 13))
        mm = m.copy(); mm.thumbnail((int(big * .78), int(big * .78)), Image.LANCZOS)
        ic.paste((236, 232, 239), ((big - mm.width) // 2, (big - mm.height) // 2), mm)
        ic.resize((lado, lado), Image.LANCZOS).save(out(f"img/{n}.png"))
    print("logo", vb, len(path))
