#!/usr/bin/env python3
"""Gera Reels de CORTES de vídeo de arquivo no layout do Bravo Cidadão (1080x1920, 30 fps, H.264 + AAC).

Uso: python3 -I corte.py corte.json saida.mp4   (gera também saida.jpg = capa)
corte.json = {
  "video": "/caminho/arquivo.mp4", "inicio": 123.4, "fim": 168.0,
  "etiqueta": "Memória trabalhista · 1997",           # faixa amarela
  "titulo": "Brizola conta a Legalidade em Forquilhinha",  # até ~60 caracteres
  "credito": "Imagens: Canal do Fraiberg",
  "legendas": [{"s": 0.0, "e": 2.4, "t": "texto falado"}, ...]  # tempos RELATIVOS ao início do corte
}
Para emendar trechos, troque video/inicio/fim por "trechos": [{"video": ..., "inicio": ..., "fim": ...}, ...]
(as legendas contam a partir do início do primeiro trecho, somando as durações).
As legendas ficam queimadas abaixo do vídeo, em letras grandes (use "destaque": true na frase-chave para pintá-la de amarelo). Confira cada uma contra o áudio:
nunca publique fala que não foi dita.
Área segura do Instagram respeitada (topo ~200 px e base ~350 px livres de texto importante).
"""
import json, os, subprocess, sys, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render import FONTS, mark, e, fit  # noqa: E402

W, H, FPS = 1080, 1920, 30
VY = 640  # topo da janela do vídeo

def moldura(p, vh):
    """PNG 1080x1920 com a janela do vídeo transparente."""
    return f'''<div style="width:{W}px;height:{H}px;position:relative;font-family:Archivo,sans-serif;color:#fff">
<div style="position:absolute;left:0;top:0;width:{W}px;height:{VY}px;background:#0B1E3F"></div>
<div style="position:absolute;left:0;top:{VY+vh}px;width:{W}px;height:{H-VY-vh}px;background:#0B1E3F"></div>
<div style="position:absolute;left:84px;top:210px;display:flex;align-items:center;gap:20px">{mark(76)}<div>
<div style="font-weight:900;font-size:36px;letter-spacing:1px;text-transform:uppercase">Bravo Cidadão</div>
<div style="font-weight:500;font-size:18px;letter-spacing:4px;text-transform:uppercase;opacity:.85;margin-top:6px">A opinião trabalhista</div></div></div>
<div style="position:absolute;left:84px;right:84px;top:350px;display:flex;flex-direction:column;gap:22px">
<div style="align-self:flex-start;background:#FFC72C;color:#0B1E3F;font-weight:700;font-size:26px;letter-spacing:3px;text-transform:uppercase;padding:10px 20px">{e(p.get("etiqueta",""))}</div>
<div style="font-weight:900;font-size:{fit(p.get("titulo",""), [(34,60),(50,52),(999,44)])}px;line-height:1.05;text-transform:uppercase;letter-spacing:-.5px">{e(p.get("titulo",""))}</div></div>
<div style="position:absolute;left:0;top:{VY-8}px;width:{W}px;height:8px;background:#0754c6"></div>
<div style="position:absolute;left:0;top:{VY+vh}px;width:{W}px;height:8px;background:#0754c6"></div>
<div style="position:absolute;left:84px;right:84px;top:{VY+vh+24}px;display:flex;justify-content:space-between;font-weight:700;font-size:24px;color:#9DB8E8">
<div>{e(p.get("credito",""))}</div><div>@bravocidadao</div></div></div>'''

def ass_time(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

def legendas_ass(leg, path, y):
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: L,Archivo Black,70,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,8,80,80,{y},1
Style: A,Archivo Black,70,&H002CC7FF,&H002CC7FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,8,80,80,{y},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [f"Dialogue: 0,{ass_time(c['s'])},{ass_time(c['e'])},{'A' if c.get('destaque') else 'L'},,0,0,0,,{c['t'].replace(chr(10), ' ').strip()}" for c in leg]
    Path(path).write_text(head + "\n".join(lines) + "\n", encoding="utf-8")

def main(src, dst):
    p = json.loads(Path(src).read_text(encoding="utf-8"))
    tmp = Path(tempfile.mkdtemp(prefix="corte-"))
    if p.get("trechos"):  # vários trechos (do mesmo vídeo ou de vídeos diferentes) emendados em sequência
        parts = []
        for i, t in enumerate(p["trechos"]):
            f = tmp / f"t{i}.mp4"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(t["inicio"]), "-t", f"{t['fim'] - t['inicio']:.3f}", "-i", t["video"],
                            "-vf", "scale=640:-2,setsar=1,fps=30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16",
                            "-c:a", "aac", "-ar", "44100", "-ac", "2", str(f)], check=True)
            parts.append(f)
        (tmp / "lista.txt").write_text("".join(f"file '{x}'\n" for x in parts))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(tmp / "lista.txt"), "-c", "copy", str(tmp / "junto.mp4")], check=True)
        p["video"] = str(tmp / "junto.mp4"); p["inicio"] = 0.0; p["fim"] = sum(t["fim"] - t["inicio"] for t in p["trechos"])
    info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                                      "-of", "json", p["video"]], capture_output=True, check=True).stdout)["streams"][0]
    vh = round(W * info["height"] / info["width"] / 2) * 2
    exe = next((x for x in ["/usr/bin/google-chrome", "/usr/bin/chromium"] if os.path.exists(x)), None)
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=exe) if exe else pw.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H})
        pg.set_content(f"<!doctype html><html><head><meta charset='utf-8'><style>{FONTS}body{{margin:0;background:transparent}}</style></head><body>{moldura(p, vh)}</body></html>")
        pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(250)
        pg.screenshot(path=str(tmp / "moldura.png"), omit_background=True, clip={"x": 0, "y": 0, "width": W, "height": H})
        b.close()
    ass = tmp / "leg.ass"; legendas_ass(p.get("legendas", []), ass, VY + vh + 90)
    dur = float(p["fim"]) - float(p["inicio"])
    fc = (f"color=c=0x0B1E3F:s={W}x{H}:r={FPS}:d={dur:.3f}[bg];"
          f"[0:v]scale={W}:{vh}:flags=lanczos,eq=contrast=1.06:saturation=1.08,setsar=1,fps={FPS}[v];"
          f"[bg][v]overlay=0:{VY}:shortest=1[a];[a][1:v]overlay=0:0[b];"
          f"[b]ass='{ass}',fade=t=in:st=0:d=0.4,fade=t=out:st={dur-0.5:.3f}:d=0.5[out];"
          f"[0:a]loudnorm=I=-16:TP=-1.5:LRA=11,highpass=f=80,afade=t=in:st=0:d=0.3,afade=t=out:st={dur-0.6:.3f}:d=0.6[aud]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(p["inicio"]), "-t", f"{dur:.3f}", "-i", p["video"],
                    "-i", str(tmp / "moldura.png"), "-filter_complex", fc, "-map", "[out]", "-map", "[aud]",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-movflags", "+faststart", dst], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(min(1.5, dur / 2)), "-i", dst, "-frames:v", "1", "-q:v", "3",
                    str(Path(dst).with_suffix(".jpg"))], check=True)
    print(dst, f"{dur:.1f}s")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
