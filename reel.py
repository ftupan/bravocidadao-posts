#!/usr/bin/env python3
"""Gera Reels do Bravo Cidadão (vídeo vertical 1080x1920, 30 fps, MP4 H.264 + AAC).

Uso: python3 -I reel.py reel.json saida.mp4  (gera também saida.jpg = capa)
Área segura: o Instagram cobre o topo (~200 px) e a base (~350 px) do Reel; o layout já respeita isso.
reel.json = {"telas": [...], "trilha": "pad" | "nenhuma" (padrão "pad"), "seed": 1}
Cada tela tem "tipo" e, opcionalmente, "duracao" (segundos; padrão calculado pelo tamanho do texto):
  abertura: etiqueta (ex. "Discurso histórico"), titulo, subtitulo (ex. "Leonel Brizola · Palácio Piratini, agosto de 1961")
  texto:    rotulo, texto (parágrafos separados por \\n)
  citacao:  texto (frase EXATA da fonte), autor
  destaque: texto curto em letras grandes (até ~70 caracteres), rotulo opcional
  fecho:    titulo, fonte, chamada (padrão "Siga @bravocidadao")
A trilha "pad" é um fundo instrumental gerado aqui mesmo (acordes suaves), sem direitos autorais.
Precisa de ffmpeg, numpy e das mesmas fontes do render.py (setup.sh).
"""
import json, os, subprocess, sys, tempfile, wave
from pathlib import Path
import numpy as np
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render import FONTS, mark, e, fit  # noqa: E402

W, H, FPS, XF = 1080, 1920, 30, 0.6

CSS = """*{box-sizing:border-box}body{margin:0;font-family:Archivo,sans-serif}h1,p{margin:0}
.t{width:1080px;height:1920px;display:flex;flex-direction:column;justify-content:space-between;padding:200px 96px 360px;overflow:hidden}
.brand{display:flex;align-items:center;gap:22px}.name{font-weight:900;font-size:40px;letter-spacing:1px;text-transform:uppercase}
.slogan{font-weight:500;font-size:20px;letter-spacing:4px;text-transform:uppercase;opacity:.85;margin-top:6px}
.label{font-weight:700;font-size:28px;letter-spacing:4px;text-transform:uppercase}
.serif{font-family:'Source Serif 4',serif;font-weight:400}.serif-i{font-family:'Source Serif 4',serif;font-style:italic;font-weight:500}
.foot{font-weight:700;font-size:30px;display:flex;justify-content:space-between;padding-top:30px}"""

def brand(dark=True):
    return f'<div class="brand">{mark(84, dark)}<div><div class="name">Bravo Cidadão</div><div class="slogan">A opinião trabalhista</div></div></div>'

def foot(color, line):
    return f'<div class="foot" style="border-top:2px solid {line};color:{color}"><div>bravocidadao.com.br</div><div>@bravocidadao</div></div>'

def abertura(p):
    return f'''<div class="t" style="background:#0754c6;color:#fff">{brand()}
<div style="display:flex;flex-direction:column;gap:44px"><div class="label" style="background:#FFC72C;color:#0B1E3F;padding:14px 24px;align-self:flex-start">{e(p.get("etiqueta",""))}</div>
<h1 style="font-weight:900;font-size:{fit(p["titulo"], [(30,128),(50,104),(80,88),(999,74)])}px;line-height:1.0;text-transform:uppercase;letter-spacing:-1px">{e(p["titulo"])}</h1>
<div style="width:120px;height:10px;background:#FFC72C"></div>
<p class="serif" style="font-size:42px;line-height:1.35;color:#DCE6F8">{e(p.get("subtitulo",""))}</p></div>
{foot("#fff","rgba(255,255,255,.35)")}</div>'''

def texto(p):
    fs = fit(p["texto"], [(220, 56), (320, 50), (450, 44), (9999, 40)])
    paras = "".join(f'<p class="serif" style="font-size:{fs}px;line-height:1.42;color:#0B1E3F">{e(x)}</p>' for x in str(p["texto"]).split("\n") if x.strip())
    return f'''<div class="t" style="background:#F6F4EF;color:#0B1E3F">{brand(False)}
<div style="display:flex;flex-direction:column;gap:40px"><div class="label" style="color:#0754c6">{e(p.get("rotulo",""))}</div>{paras}</div>
{foot("#0754c6","#0754c6")}</div>'''

def citacao(p):
    fs = fit(p["texto"], [(90, 78), (140, 68), (200, 60), (280, 54), (9999, 48)])
    return f'''<div class="t" style="background:#0B1E3F;color:#fff">{brand()}
<div style="display:flex;flex-direction:column;gap:48px"><svg width="150" height="150" viewBox="34 12 24 24"><path d="M36 12H44L40 22H44V36H34V22Z M50 12H58L54 22H58V36H48V22Z" fill="#FFC72C"/></svg>
<p class="serif-i" style="font-size:{fs}px;line-height:1.24">{e(p["texto"])}</p>
<div style="display:flex;align-items:center;gap:22px"><div style="width:70px;height:7px;background:#FFC72C"></div><div class="label" style="font-size:32px;color:#FFC72C">{e(p.get("autor",""))}</div></div></div>
{foot("#fff","rgba(255,255,255,.3)")}</div>'''

def destaque(p):
    return f'''<div class="t" style="background:#FFC72C;color:#0B1E3F">{brand(False)}
<div style="display:flex;flex-direction:column;gap:40px"><div class="label" style="color:#0754c6">{e(p.get("rotulo",""))}</div>
<h1 style="font-weight:900;font-size:{fit(p["texto"], [(30,120),(50,100),(80,84),(999,70)])}px;line-height:1.02;text-transform:uppercase;letter-spacing:-1px">{e(p["texto"])}</h1></div>
{foot("#0B1E3F","#0B1E3F")}</div>'''

def fecho(p):
    return f'''<div class="t" style="background:#0754c6;color:#fff">{brand()}
<div style="display:flex;flex-direction:column;gap:50px">{mark(260)}
<h1 style="font-weight:900;font-size:{fit(p.get("titulo",""), [(40,92),(70,78),(999,66)])}px;line-height:1.02;text-transform:uppercase">{e(p.get("titulo",""))}</h1>
<div style="display:flex;flex-direction:column;gap:14px"><div class="label" style="color:#FFC72C">Fonte</div><p class="serif" style="font-size:36px;line-height:1.4">{e(p.get("fonte",""))}</p></div>
<div style="background:#FFC72C;color:#0B1E3F;font-weight:900;font-size:46px;padding:26px 34px;align-self:flex-start">{e(p.get("chamada","Siga @bravocidadao"))}</div></div>
{foot("#fff","rgba(255,255,255,.35)")}</div>'''

TIPOS = {"abertura": abertura, "texto": texto, "citacao": citacao, "destaque": destaque, "fecho": fecho}

def dur(p):
    if p.get("duracao"): return float(p["duracao"])
    n = sum(len(str(p.get(k, ""))) for k in ("titulo", "texto", "subtitulo", "fonte"))
    return round(min(8.0, max(3.0, 1.8 + n / 20)), 1)  # ~20 caracteres por segundo de leitura

def trilha(path, total, seed=1):
    """Fundo instrumental suave: acordes Am–F–C–G em pad com baixo leve. Sem direitos autorais."""
    sr = 44100; t = np.arange(int(sr * total)) / sr
    rng = np.random.default_rng(seed)
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    prog = [[57, 60, 64, 69], [53, 57, 60, 65], [48, 55, 60, 64], [55, 59, 62, 67]]  # Am F C G
    seg = 4.0; out = np.zeros_like(t)
    for k in range(int(np.ceil(total / seg)) + 1):
        notes = prog[k % 4]; t0 = k * seg
        idx = (t >= t0 - 0.5) & (t < t0 + seg + 1.5)
        tt = t[idx] - t0
        env = np.clip((tt + 0.5) / 1.2, 0, 1) * np.clip((seg + 1.5 - tt) / 1.6, 0, 1)
        s = np.zeros_like(tt)
        for m in notes:
            for det in (-0.12, 0.0, 0.12):
                f = hz(m) * 2 ** (det / 12)
                s += np.sin(2 * np.pi * f * tt + rng.uniform(0, 6.28)) * (0.55 if det == 0 else 0.25)
                s += 0.18 * np.sin(4 * np.pi * f * tt)
        s += 0.9 * np.sin(2 * np.pi * hz(notes[0] - 12) * tt) * np.exp(-((tt % 2.0)) * 1.6)  # baixo pulsando a cada 2 s
        out[idx] += s * env
    out *= 1 + 0.06 * np.sin(2 * np.pi * 0.25 * t)
    fade = np.minimum(1, np.minimum(t / 1.5, (total - t) / 2.0)).clip(0, 1)
    out = out * fade; out = out / (np.abs(out).max() + 1e-9) * 0.22
    st = np.stack([out, np.roll(out, int(0.012 * sr))], axis=1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((st * 32767).astype(np.int16).tobytes())

def main(src, dst):
    cfg = json.loads(Path(src).read_text(encoding="utf-8"))
    telas = cfg["telas"]; tmp = Path(tempfile.mkdtemp(prefix="reel-"))
    exe = next((x for x in ["/usr/bin/google-chrome", "/usr/bin/chromium"] if os.path.exists(x)), None)
    pngs = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=exe) if exe else pw.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H})
        for i, p in enumerate(telas, 1):
            pg.set_content(f"<!doctype html><html lang='pt-BR'><head><meta charset='utf-8'><style>{FONTS}{CSS}</style></head><body>{TIPOS[p['tipo']](p)}</body></html>")
            pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(250)
            f = tmp / f"tela-{i:02d}.png"; pg.screenshot(path=str(f), clip={"x": 0, "y": 0, "width": W, "height": H})
            pngs.append(f)
        b.close()
    ds = [dur(p) for p in telas]
    total = sum(ds) - XF * (len(ds) - 1)
    # cada tela: imagem parada com aproximação lenta (zoom de 0% a 3%)
    clips = []
    for i, (f, d) in enumerate(zip(pngs, ds)):
        c = tmp / f"c{i:02d}.mp4"; n = int(d * FPS)
        vf = (f"scale={W*2}:{H*2},zoompan=z='1+0.03*on/{n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s={W}x{H}:fps={FPS},format=yuv420p")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(f), "-t", str(d), "-vf", vf,
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", str(c)], check=True)
        clips.append(c)
    args = []; [args.extend(["-i", str(c)]) for c in clips]
    chain, last, off = [], "[0:v]", 0.0
    for i in range(1, len(clips)):
        off += ds[i - 1] - XF
        out = f"[v{i}]"; chain.append(f"{last}[{i}:v]xfade=transition=fade:duration={XF}:offset={off:.3f}{out}"); last = out
    video = tmp / "video.mp4"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", *args]
    if chain: cmd += ["-filter_complex", ";".join(chain), "-map", last]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(FPS), str(video)]
    subprocess.run(cmd, check=True)
    final = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(video)]
    if cfg.get("trilha", "pad") != "nenhuma":
        wav = tmp / "trilha.wav"; trilha(wav, total, cfg.get("seed", 1))
        final += ["-i", str(wav), "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest"]
    else:
        final += ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-c:v", "copy", "-c:a", "aac", "-shortest"]
    final += ["-movflags", "+faststart", dst]
    subprocess.run(final, check=True)
    # capa do Reel (primeira tela) ao lado do vídeo
    Path(dst).with_suffix(".jpg").write_bytes(b"")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(pngs[0]), "-q:v", "3", str(Path(dst).with_suffix(".jpg"))], check=True)
    print(dst, f"{total:.1f}s", len(telas), "telas")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
