#!/usr/bin/env python3
"""Gera os cards do Bravo Cidadão (1080x1350 PNG).

Uso: python3 render.py posts.json saida/
posts.json = lista de objetos, cada um com "tipo" e os campos do modelo:
  citacao:  texto, autor
  data:     dia (ex. "1º de maio"), ano, titulo, texto
  artigo:   secao, titulo, autor, imagem (URL ou caminho, opcional)
  numeros:  rotulo, titulo (manchete com o número), texto, itens [{valor, destaque}] — capa da série Bravo em Números (mini-gráfico)
  barras:   rotulo, titulo, subtitulo, itens [{nome, valor, destaque?, referencia?}], formato (reais|reais2|pct|dec1|int), fonte, pagina
  memoria:  titulo, imagem (caminho/URL), data, credito, ajuste (contain|cover), serie (default "Memória de Criciúma") — capa com foto de arquivo
  foto:     imagem, legenda, credito, rotulo, pagina, ajuste (contain padrão | cover) — slide interno com foto
  noticia:  manchete, fonte, comentario
  slide:    rotulo, titulo (opcional), texto (parágrafos separados por \n), pagina ("2/4"), tema (azul|escuro|claro)
  fecho:    titulo, fonte, chamada, pagina
Qualquer tipo aceita "arraste": true (capa de carrossel: mostra "Arraste →" no rodapé).
Fontes: npm i @fontsource/archivo @fontsource/source-serif-4 (na mesma pasta).
"""
import base64, html, json, os, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
FS = HERE / "node_modules" / "@fontsource"

def font(face, path, weight, style="normal"):
    b = base64.b64encode((FS / path).read_bytes()).decode()
    return f"@font-face{{font-family:'{face}';font-weight:{weight};font-style:{style};src:url(data:font/woff2;base64,{b}) format('woff2');}}"

FONTS = "".join([
    font("Archivo", "archivo/files/archivo-latin-500-normal.woff2", 500),
    font("Archivo", "archivo/files/archivo-latin-700-normal.woff2", 700),
    font("Archivo", "archivo/files/archivo-latin-900-normal.woff2", 900),
    font("Archivo", "archivo/files/archivo-latin-ext-900-normal.woff2", 900) if (FS/"archivo/files/archivo-latin-ext-900-normal.woff2").exists() else "",
    font("Source Serif 4", "source-serif-4/files/source-serif-4-latin-400-normal.woff2", 400),
    font("Source Serif 4", "source-serif-4/files/source-serif-4-latin-500-italic.woff2", 500, "italic"),
])

Q = "M36 12H44L40 22H44V36H34V22Z M50 12H58L54 22H58V36H48V22Z"
def mark(h, dark=True):
    w = round(h * 92 / 124)
    up, qt, tail = ("#ffffff", "#0754c6", "#ffffff") if dark else ("#0754c6", "#FFC72C", "#0754c6")
    return (f'<svg width="{w}" height="{h}" viewBox="0 0 92 124"><rect width="24" height="100" fill="#FFC72C"/>'
            f'<path d="M24 0H58A26 26 0 0 1 58 52H24Z" fill="{up}"/><path d="M24 52H64A24 24 0 0 1 64 100H24Z" fill="#3FA34D"/>'
            f'<path d="M0 104H24V124Z" fill="{tail}"/><path d="{Q}" fill="{qt}"/></svg>')

def header(tag, tag_style):
    return (f'<div class="row"><div class="brand">{mark(84)}<div><div class="name">Bravo Cidadão</div>'
            f'<div class="slogan">A opinião trabalhista</div></div></div><div class="tag" style="{tag_style}">{tag}</div></div>')

FOOT = '<div class="row foot"><div>bravocidadao.com.br</div><div>@bravocidadao</div></div>'
e = lambda s: html.escape(str(s or "")).replace("R$ ", "R$\u00a0")

def fit(text, sizes):
    """Escolhe um tamanho de fonte menor para textos longos."""
    n = len(text or "")
    for limit, size in sizes:
        if n <= limit: return size
    return sizes[-1][1]

def citacao(p):
    fs = fit(p["texto"], [(120, 64), (180, 54), (260, 46), (9999, 40)])
    return f'''<div class="card pad" style="background:#0754c6;color:#fff">{header("Citação","border:2px solid #fff")}
<div class="col" style="gap:40px"><svg width="120" height="120" viewBox="34 12 24 24"><path d="{Q}" fill="#FFC72C"/></svg>
<p class="serif-i" style="font-size:{fs}px;line-height:1.22">{e(p["texto"])}</p>
<div style="display:flex;align-items:center;gap:20px"><div style="width:64px;height:6px;background:#FFC72C"></div>
<div class="label" style="font-size:30px;color:#FFC72C">{e(p["autor"])}</div></div></div>
<div class="row foot" style="border-top:2px solid rgba(255,255,255,.35)"><div>bravocidadao.com.br</div><div>@bravocidadao</div></div></div>'''

def data(p):
    return f'''<div class="card" style="background:#F6F4EF;color:#0B1E3F">
<div style="background:#0754c6;color:#fff;padding:56px 96px">{header(e(p.get("etiqueta","Neste dia")),"background:#FFC72C;color:#0B1E3F")}</div>
<div class="col" style="flex-grow:1;padding:72px 96px 64px;justify-content:space-between">
<div><div style="font-weight:900;font-size:128px;line-height:.95;letter-spacing:-3px;color:#0754c6;text-transform:uppercase">{e(p["dia"])}</div>
<div style="font-weight:900;font-size:120px;line-height:1">{e(p["ano"])}</div></div>
<div class="col" style="gap:28px"><h1 style="font-size:{fit(p["titulo"], [(70,58),(110,48),(999,42)])}px;line-height:1.1">{e(p["titulo"])}</h1>
<p class="serif" style="font-size:{fit(p["texto"], [(220,34),(320,30),(999,26)])}px;line-height:1.4;color:#2B3A55">{e(p["texto"])}</p></div>
<div class="row foot" style="border-top:3px solid #0754c6;color:#0754c6"><div>bravocidadao.com.br</div><div>@bravocidadao</div></div></div></div>'''

def artigo(p):
    img = p.get("imagem")
    if img and not str(img).startswith(("http", "data:")):
        img = "data:image/" + Path(img).suffix.lstrip(".").replace("jpg", "jpeg") + ";base64," + base64.b64encode(Path(img).read_bytes()).decode()
    top = (f'<img src="{e(img)}" style="width:100%;height:100%;object-fit:cover">' if img else
           f'<div style="width:100%;height:100%;background:#0754c6;position:relative;overflow:hidden"><div style="position:absolute;right:80px;bottom:-60px;opacity:.95">{mark(560)}</div></div>')
    return f'''<div class="card" style="background:#fff;color:#0B1E3F"><div style="height:600px;position:relative;overflow:hidden">{top}
<div style="position:absolute;left:96px;top:56px;display:flex;align-items:center;gap:14px;background:#0754c6;color:#fff;padding:14px 24px">{mark(48)}<div class="name" style="font-size:28px">Bravo Cidadão</div></div></div>
<div class="col" style="flex-grow:1;padding:56px 96px;justify-content:space-between"><div class="col" style="gap:28px">
<div style="display:flex;gap:16px;align-items:center"><div class="label" style="background:#FFC72C;padding:10px 20px">{e(p.get("secao","Artigo"))}</div><div class="label" style="color:#0754c6">Novo no site</div></div>
<h1 style="font-size:{fit(p["titulo"], [(70,64),(110,54),(999,46)])}px;line-height:1.08;letter-spacing:-1px">{e(p["titulo"])}</h1>
<div style="font-weight:500;font-size:28px;color:#4A5A75">Por {e(p.get("autor","Redação"))}</div></div>
<div class="row" style="background:#0754c6;color:#fff;padding:28px 36px;font-size:28px;font-weight:700"><div>Leia no link da bio</div><div>@bravocidadao</div></div></div></div>'''

def _img(img):
    if img and not str(img).startswith(("http", "data:")):
        img = "data:image/" + Path(img).suffix.lstrip(".").lower().replace("jpg", "jpeg") + ";base64," + base64.b64encode(Path(img).read_bytes()).decode()
    return img

def memoria(p):
    """Capa da série Memória de Criciúma/SC: foto de arquivo + título."""
    img = _img(p.get("imagem"))
    fit_ = p.get("ajuste", "contain")
    top = ((f'<img src="{e(img)}" style="position:absolute;inset:-40px;width:calc(100% + 80px);height:calc(100% + 80px);object-fit:cover;filter:blur(28px) brightness(.45)">' if fit_ == "contain" else '') +
           f'<img src="{e(img)}" style="position:relative;width:100%;height:100%;object-fit:{fit_}">' if img else
           f'<div style="width:100%;height:100%;background:#0B1E3F;position:relative;overflow:hidden"><div style="position:absolute;right:80px;bottom:-60px;opacity:.9">{mark(560)}</div></div>')
    cred = p.get("credito", "")
    return f'''<div class="card" style="background:#F6F4EF;color:#0B1E3F"><div style="height:{p.get("altura_foto",700)}px;position:relative;overflow:hidden;background:#0B1E3F">{top}
<div style="position:absolute;left:96px;top:56px;display:flex;align-items:center;gap:14px;background:#0754c6;color:#fff;padding:14px 24px">{mark(48)}<div class="name" style="font-size:28px">Bravo Cidadão</div></div>
{f'<div style="position:absolute;right:0;bottom:0;background:rgba(11,30,63,.82);color:#fff;font-size:20px;font-weight:500;padding:10px 20px">{e(cred)}</div>' if cred else ''}</div>
<div class="col" style="flex-grow:1;padding:48px 96px 56px;justify-content:space-between"><div class="col" style="gap:24px">
<div style="display:flex;gap:16px;align-items:center"><div class="label" style="background:#FFC72C;padding:10px 20px">{e(p.get("serie","Memória de Criciúma"))}</div><div class="label" style="color:#0754c6">{e(p.get("data",""))}</div></div>
<h1 style="font-size:{fit(p["titulo"], [(60,62),(100,52),(999,44)])}px;line-height:1.08;letter-spacing:-1px">{e(p["titulo"])}</h1></div>
<div class="row foot" style="border-top:3px solid #0754c6;color:#0754c6"><div>bravocidadao.com.br</div><div>@bravocidadao</div></div></div></div>'''

def foto(p):
    """Slide interno com foto de arquivo, legenda e crédito."""
    img = _img(p["imagem"])
    return f'''<div class="card" style="background:#0B1E3F;color:#fff"><div style="height:{p.get("altura_foto",860)}px;overflow:hidden;position:relative;background:#0B1E3F">{f'<img src="{e(img)}" style="position:absolute;inset:-40px;width:calc(100% + 80px);height:calc(100% + 80px);object-fit:cover;filter:blur(28px) brightness(.45)">' if p.get("ajuste","contain")=="contain" else ''}<img src="{e(img)}" style="position:relative;width:100%;height:100%;object-fit:{p.get("ajuste","contain")}"></div>
<div class="col" style="flex-grow:1;padding:40px 96px 48px;justify-content:space-between"><div class="col" style="gap:14px">
<div class="label" style="color:#FFC72C">{e(p.get("rotulo",""))}</div>
<p class="serif" style="font-size:{fit(p.get("legenda",""), [(120,34),(220,30),(999,26)])}px;line-height:1.35">{e(p.get("legenda",""))}</p>
<div style="font-size:20px;color:#9DB8E8">{e(p.get("credito",""))}</div></div>
<div class="row foot" style="border-top:2px solid rgba(255,255,255,.3)"><div>{e(str(p.get("pagina","")))}</div><div>@bravocidadao</div></div></div></div>'''


def _fmt(v, formato):
    if formato == "reais": return "R$\u00a0" + f"{v:,.0f}".replace(",", ".")
    if formato == "reais2": return "R$\u00a0" + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    if formato == "pct": return f"{v:.1f}%".replace(".", ",")
    if formato == "dec1": return f"{v:.1f}".replace(".", ",")
    return f"{v:,.0f}".replace(",", ".")

def numeros(p):
    """Capa da série Bravo em Números: manchete com o número, texto curto e mini-gráfico de barras."""
    vals = [float(x["valor"]) for x in p.get("itens", [])][:16]
    mx = max(vals) if vals else 1
    if vals and min(vals) < 0:
        top = max(0.0, mx); mn = min(vals); sc = 250 / ((top - mn) or 1)
        bars = "".join(f'<div style="flex:1;align-self:flex-start;margin-top:{(top - max(v, 0)) * sc:.0f}px;height:{max(6, abs(v) * sc):.0f}px;background:{"#FFC72C" if x.get("destaque") else "rgba(255,255,255,.35)"}"></div>'
                       for v, x in zip(vals, p.get("itens", [])[:16]))
    else:
        bars = "".join(f'<div style="flex:1;height:{max(6, v / mx * 260):.0f}px;background:{"#FFC72C" if x.get("destaque") else "rgba(255,255,255,.35)"}"></div>'
                       for v, x in zip(vals, p.get("itens", [])[:16]))
    return f'''<div class="card pad" style="background:#0B1E3F;color:#fff">{header("Bravo em Números","background:#FFC72C;color:#0B1E3F")}
<div class="col" style="gap:30px"><div class="label" style="color:#9DB8E8">{e(p.get("rotulo",""))}</div>
<h1 style="font-size:{fit(p["titulo"], [(70,66),(110,56),(999,48)])}px;line-height:1.06;letter-spacing:-1px">{e(p["titulo"])}</h1>
<p class="serif" style="font-size:{fit(p.get("texto",""), [(180,34),(280,30),(999,27)])}px;line-height:1.4;color:#C9D6EE">{e(p.get("texto",""))}</p></div>
<div style="display:flex;align-items:flex-end;gap:14px;height:270px;border-bottom:3px solid rgba(255,255,255,.4)">{bars}</div>
<div class="row foot" style="border-top:2px solid rgba(255,255,255,.3)"><div>bravocidadao.com.br</div><div>@bravocidadao</div></div></div>'''

def barras(p):
    """Ranking em barras horizontais. itens: [{nome, valor, destaque?, referencia?}]; formato: reais|pct|dec1|int."""
    its = p["itens"]; mx = max(float(x["valor"]) for x in its); fm = p.get("formato", "reais")
    mn = min(0.0, min(float(x["valor"]) for x in its)); top = max(0.0, mx); span = (top - mn) or 1
    n = len(its); fs = 30 if n <= 8 else 26 if n <= 11 else 23 if n <= 16 else 21; gap = 22 if n <= 8 else 14 if n <= 11 else 9 if n <= 16 else 4
    rows = ""
    for x in its:
        v = float(x["valor"]); cor = "#FFC72C" if x.get("destaque") else "#0B1E3F" if x.get("referencia") else "#0754c6"
        nome = f'<b>{e(x["nome"])}</b>' if x.get("destaque") or x.get("referencia") else e(x["nome"])
        bh = 12 if n <= 11 else 9 if n <= 16 else 7
        if mn >= 0:
            bar = f'<div style="height:100%;width:{v / mx * 100:.1f}%;background:{cor}"></div>'
        else:
            bar = (f'<div style="position:absolute;top:0;height:100%;left:{(min(v, 0) - mn) / span * 100:.1f}%;width:{abs(v) / span * 100:.1f}%;background:{cor}"></div>'
                   f'<div style="position:absolute;top:-3px;height:{bh + 6}px;left:{-mn / span * 100:.1f}%;width:3px;background:#0B1E3F"></div>')
        rows += (f'<div class="col" style="gap:6px"><div class="row" style="font-size:{fs}px;font-weight:500;color:#0B1E3F"><div>{nome}</div>'
                 f'<div style="font-weight:900">{e(_fmt(v, fm))}</div></div><div style="position:relative;height:{bh}px;background:#E4E0D6">'
                 f'{bar}</div></div>')
    return f'''<div class="card pad" style="background:#F6F4EF;color:#0B1E3F">{header(e(p.get("pagina","")),"border:2px solid #0B1E3F;color:#0B1E3F")}
<div class="col" style="gap:14px"><div class="label" style="color:#0754c6">{e(p.get("rotulo",""))}</div>
<h1 style="font-size:{fit(p.get("titulo",""), [(40,58),(70,48),(999,42)])}px;line-height:1.05">{e(p.get("titulo",""))}</h1>
<div style="font-size:24px;font-weight:500;color:#4A5A75">{e(p.get("subtitulo",""))}</div></div>
<div class="col" style="gap:{gap}px">{rows}</div>
<div style="font-size:20px;color:#4A5A75;line-height:1.35">{e(p.get("fonte",""))}</div>
<div class="row foot" style="border-top:3px solid #0754c6;color:#0754c6;padding-top:22px"><div>bravocidadao.com.br</div><div>@bravocidadao</div></div></div>'''

def noticia(p):
    return f'''<div class="card pad" style="background:#0B1E3F;color:#fff">{header("Análise do dia","background:#FFC72C;color:#0B1E3F")}
<div class="col" style="gap:24px"><div class="label" style="color:#9DB8E8">A notícia</div>
<h1 style="font-size:{fit(p["manchete"], [(70,60),(110,50),(999,44)])}px;line-height:1.1">{e(p["manchete"])}</h1>
<div style="font-weight:500;font-size:24px;color:#9DB8E8">Fonte: {e(p["fonte"])}</div></div>
<div class="col" style="background:#0754c6;padding:48px 52px;gap:20px"><div class="label" style="color:#FFC72C">O olhar trabalhista</div>
<p class="serif" style="font-size:{fit(p["comentario"], [(220,36),(320,31),(999,27)])}px;line-height:1.4">{e(p["comentario"])}</p></div>
<div class="row foot" style="border-top:2px solid rgba(255,255,255,.3)"><div>bravocidadao.com.br</div><div>@bravocidadao</div></div></div>'''

TEMAS = {"azul": ("#0754c6", "#ffffff", "#FFC72C", "#ffffff"), "escuro": ("#0B1E3F", "#ffffff", "#FFC72C", "#C9D6EE"),
         "claro": ("#F6F4EF", "#0B1E3F", "#0754c6", "#2B3A55")}

def slide(p):
    """Slide de texto do carrossel: rotulo, titulo (opcional), texto, pagina (ex. 2/4), tema azul|escuro|claro."""
    bg, fg, acc, body = TEMAS.get(p.get("tema", "claro"), TEMAS["claro"])
    tagst = f"border:2px solid {fg};color:{fg}"
    tit = p.get("titulo")
    th = f'<h1 style="font-size:{fit(tit, [(60,62),(100,52),(999,44)])}px;line-height:1.1;color:{fg}">{e(tit)}</h1>' if tit else ""
    fs = fit(p["texto"], [(300, 40), (450, 36), (600, 32), (800, 29), (9999, 26)])
    paras = "".join(f'<p class="serif" style="font-size:{fs}px;line-height:1.45;color:{body};margin:0">{e(x)}</p>' for x in str(p["texto"]).split("\n") if x.strip())
    line = "rgba(255,255,255,.35)" if p.get("tema", "claro") != "claro" else acc
    return f'''<div class="card pad" style="background:{bg};color:{fg}">{header(e(p.get("pagina","")), tagst)}
<div class="col" style="gap:34px"><div class="label" style="font-size:26px;color:{acc}">{e(p.get("rotulo",""))}</div>{th}
<div class="col" style="gap:24px">{paras}</div></div>
<div class="row foot" style="border-top:2px solid {line};color:{fg}"><div>bravocidadao.com.br</div><div>@bravocidadao</div></div></div>'''

def fecho(p):
    """Último slide: fonte do conteúdo e chamada para seguir / ler no site."""
    return f'''<div class="card pad" style="background:#0754c6;color:#fff">{header(e(p.get("pagina","")), "border:2px solid #fff")}
<div class="col" style="gap:40px">{mark(220, True)}
<h1 style="font-family:Archivo;font-weight:900;font-size:76px;line-height:1;text-transform:uppercase;color:#fff">{e(p.get("titulo","Siga o Bravo Cidadão"))}</h1>
<div class="col" style="gap:12px"><div class="label" style="font-size:24px;color:#FFC72C">Fonte</div>
<p class="serif" style="font-size:30px;line-height:1.4;color:#fff;margin:0">{e(p.get("fonte",""))}</p></div>
<div style="background:#FFC72C;color:#0B1E3F;font-weight:900;font-size:38px;padding:22px 30px;align-self:flex-start">{e(p.get("chamada","Leia mais em bravocidadao.com.br"))}</div></div>
<div class="row foot" style="border-top:2px solid rgba(255,255,255,.35)"><div>bravocidadao.com.br</div><div>@bravocidadao</div></div></div>'''

CSS = """*{box-sizing:border-box}body{margin:0;font-family:Archivo,sans-serif}h1,p{margin:0;font-weight:900}
p{font-weight:inherit}.card{width:1080px;height:1350px;display:flex;flex-direction:column;overflow:hidden}
.pad{padding:88px 96px;justify-content:space-between}.col{display:flex;flex-direction:column}
.row{display:flex;justify-content:space-between;align-items:center}.brand{display:flex;align-items:center;gap:22px}
.name{font-weight:900;font-size:40px;letter-spacing:1px;text-transform:uppercase}
.slogan{font-weight:500;font-size:20px;letter-spacing:4px;text-transform:uppercase;opacity:.85;margin-top:6px}
.tag,.label{font-weight:700;font-size:22px;letter-spacing:3px;text-transform:uppercase}.tag{padding:12px 22px}
.foot{padding-top:30px;font-size:26px;font-weight:700}.serif{font-family:'Source Serif 4',serif;font-weight:400}
.serif-i{font-family:'Source Serif 4',serif;font-style:italic;font-weight:500}"""

TIPOS = {"numeros": numeros, "barras": barras, "memoria": memoria, "foto": foto, "citacao": citacao, "data": data, "artigo": artigo, "noticia": noticia, "slide": slide, "fecho": fecho}

def main(src, out):
    posts = json.loads(Path(src).read_text(encoding="utf-8"))
    os.makedirs(out, exist_ok=True)
    exe = next((x for x in ["/usr/bin/google-chrome", "/usr/bin/chromium"] if os.path.exists(x)), None)
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=exe) if exe else pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1080, "height": 1350})
        for i, p in enumerate(posts, 1):
            body = TIPOS[p["tipo"]](p)
            if p.get("arraste"):  # capa de carrossel: troca o @ do rodapé por "Arraste →"
                k = body.rfind("@bravocidadao</div>")
                if k >= 0: body = body[:k] + "Arraste →</div>" + body[k + len("@bravocidadao</div>"):]
            pg.set_content(f"<!doctype html><html lang='pt-BR'><head><meta charset='utf-8'><style>{FONTS}{CSS}</style></head><body>{body}</body></html>")
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(300)
            f = Path(out) / f"post-{i}-{p['tipo']}.png"
            pg.screenshot(path=str(f), clip={"x": 0, "y": 0, "width": 1080, "height": 1350})
            print(f)
        b.close()

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
