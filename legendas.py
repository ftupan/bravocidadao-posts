import json, sys, re
def chunks(jsonf, ini, fim, fix={}, maxc=26):
    d = json.load(open(jsonf)); words = [w for s in d for w in s['words'] if w['s'] >= ini - 0.05 and w['e'] <= fim + 0.05]
    out, cur = [], []
    def flush():
        if cur:
            t = ' '.join(x['w'].strip() for x in cur)
            for a, b in fix.items(): t = re.sub(a, b, t)
            out.append({"s": round(max(0, cur[0]['s'] - ini), 2), "e": round(cur[-1]['e'] - ini, 2), "t": t})
    for w in words:
        txt = ' '.join(x['w'].strip() for x in cur + [w])
        if cur and (len(txt) > maxc or w['s'] - cur[-1]['e'] > 0.6): flush(); cur = []
        cur.append(w)
        if re.search(r'[.!?]$', w['w'].strip()): flush(); cur = []
    flush()
    for i in range(len(out) - 1):  # emenda pequenas lacunas para a legenda não piscar
        if out[i + 1]['s'] - out[i]['e'] < 0.35: out[i]['e'] = out[i + 1]['s']
    return out
if __name__ == "__main__":
    print(json.dumps(chunks(sys.argv[1], float(sys.argv[2]), float(sys.argv[3])), ensure_ascii=False, indent=0))
