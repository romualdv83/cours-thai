#!/usr/bin/env python3
"""Redessine l'arbre complet (D.svg, D.boxes, D.box) de arbre.js à partir des familles.
À relancer après tout ajout de personne ou de lien : python3 outils/arbre_complet.py (graphviz requis). Il réordonne les fratries pour raccourcir au maximum les traits."""
import json, re, subprocess, html, pathlib, sys, time, hashlib
# sans argument : arbre complet (arbre.js), puis un arbre « lignée » par personne (lignee/<clé>.json) ;
# « lignee <clé> » : seulement la lignée de cette personne (ses ancêtres, elle, ses descendants)
LIGNEE = len(sys.argv) > 2 and sys.argv[1] == 'lignee'
RACINE = sys.argv[2] if LIGNEE else 'ro'
T0 = time.time()
ICI = pathlib.Path(__file__).resolve().parent.parent
a = (ICI/'arbre.js').read_text(encoding='utf-8'); i = a.index('const D=')+8
D, end = json.JSONDecoder().raw_decode(a[i:]); code = a[i+end:]
K, F = D['keys'], D['fiches']; IDX = {k: n for n, k in enumerate(K)}

lit = re.search(r'const FAM=\[(.*?)\]\s*\.map', code, re.S).group(1)
FAM = [[r[0].split(','), r[1].split(',') if r[1] else [], r[2] if len(r) > 2 else ''] for r in json.loads('['+lit.replace("'", '"')+']')]
for k, p, m in D.get('unions', []):
    if any(k in f[0] and p in f[0] for f in FAM): continue
    seul = next((f for f in FAM if f[0] == [p] and f[1]), None)
    if seul: seul[0].append(k); seul[2] = seul[2] or ('?' if m == 'date ?' else m)
    else: FAM.append([[p, k], [], '?' if m == 'date ?' else m])
FAM = [[[x for x in p if x in IDX], [x for x in c if x in IDX], m] for p, c, m in FAM]

def span(k, t):
    m = re.search(r'<span>'+t+r' : (.*?)</span>', F[IDX[k]][1]); return m.group(1) if m else ''
def res(k):
    m = re.search(r'<span class="res">(.*?)</span>', F[IDX[k]][1]); return m.group(1) if m else ''
def an(t):
    m = re.search(r'\b(1[6-9]\d\d|20\d\d)\b', t)
    return (('v. ' if 'vers' in t[:m.start()] else '')+m.group(1)) if m else ''
def dates(k):
    n, m = an(span(k, 'Naissance')), an(span(k, 'Décès'))
    if not n and not m:
        r = res(k); x = re.search(r'(?:née?|baptisée?)\s[^–†]*', r); y = re.search(r'†[^–]*', r)
        n, m = an(x.group(0)) if x else '', an(y.group(0)) if y else ''
    if n and m: return n+' – '+m
    if n: return ('née ' if 'née' in res(k) else 'né ')+n
    return '† '+m if m else ''
def nom(k):
    return html.unescape(re.sub('<[^>]+>', '', re.search(r'<b>(.*?)</b>', F[IDX[k]][1]).group(1))).strip()
maj = lambda w: len(w.strip('★()')) > 1 and w == w.upper() and w != w.lower()
def parts(k):
    w = nom(k).replace(' ★', '').split(' ')
    return ' '.join(x for x in w if not maj(x)), ' '.join(x for x in w if maj(x)), ' ★' if '★' in nom(k) else ''

# lignée directe
direct, pile = set(), [RACINE]
while pile:
    k = pile.pop()
    if k in direct: continue
    direct.add(k)
    for p, c, _ in FAM:
        if k in c: pile += p

if LIGNEE:  # ancêtres directs + descendants de ro (avec l'autre parent de leurs enfants)
    desc, pile = set(), [RACINE]
    while pile:
        k = pile.pop()
        for p, c, _ in FAM:
            if k in p:
                for x in c:
                    if x not in desc: desc.add(x); pile.append(x)
    coparents = {q for p, c, _ in FAM if c and any(x in desc or x == RACINE for x in p) for q in p}
    lign = direct | desc
    garde = lign | coparents
    FAM = [[[x for x in p if x in garde], [x for x in c if x in lign], m] for p, c, m in FAM]
    FAM = [f for f in FAM if f[1] and f[0]]
    keep = [n for n, k in enumerate(K) if k in garde]
    K, F = [K[n] for n in keep], [F[n] for n in keep]; IDX = {k: n for n, k in enumerate(K)}
    SIG = hashlib.md5(json.dumps([K, F, FAM, sorted(lign), 4], ensure_ascii=False).encode()).hexdigest()[:12]
    SORTIE = ICI/'lignee'/(RACINE+'.json')
    try:
        if json.loads(SORTIE.read_text(encoding='utf-8')).get('sig') == SIG: sys.exit(0)  # rien n'a changé pour cette lignée
    except FileNotFoundError: pass
# blocs : les époux côte à côte
W, H, G, B = 176, 92, 92, {}
couples = [(n, f) for n, f in enumerate(FAM) if len(f[0]) == 2]
adj = {k: [] for k in K}
def an_m(m):
    x = re.search(r'\d{4}$', m); return int(x.group(0)) if x else 9999
def anee(k, t='Naissance'):
    x = an(span(k, t)); return int(x[-4:]) if x else 9999
for n, (p, c, m) in couples:
    q = min([an_m(m)]+[anee(x) for x in c])
    for u, v in ((p[0], p[1]), (p[1], p[0])):
        mort = anee(v, 'Décès')
        adj[u].append(((min(q, mort), mort), v, n))
# on ne numérote les unions de quelqu'un que si leur ordre est connu pour chacune
sur = {k: all(q[0] < 9999 for q, _, _ in l) for k, l in adj.items()}
blocs, vu = [], set()
for k in sorted(K, key=lambda k: -len(adj[k])):
    if k in vu: continue
    vu.add(k); autres = [o for _, o, _ in sorted(adj[k]) if o not in vu]
    vu.update(autres)
    gauche = []
    if len(autres) == 1:
        p = next(f[0] for f in FAM if len(f[0]) == 2 and set(f[0]) == {k, autres[0]})
        ordre = list(p)
    elif autres:  # la personne au centre, le conjoint lui-même remarié au bord
        s1 = next((o for o in autres if len(adj[o]) > 1), autres[0])
        ordre = [s1, k]+[o for o in autres if o != s1]
    else:
        ordre = [k]
    for o in list(autres):  # autres unions du conjoint
        for _, q, _ in sorted(adj[o]):
            if q not in vu:
                ordre = [q]+ordre if o == ordre[0] else ordre+[q]; vu.add(q)
    blocs.append(ordre)
bloc = {k: (b, j) for b, l in enumerate(blocs) for j, k in enumerate(l)}

dot = ['digraph G{rankdir=TB;nodesep=0.75;ranksep=2.3;ordering=out;node[shape=plain];edge[arrowhead=none];']
for b, l in enumerate(blocs):
    cells = []
    for j, k in enumerate(l):
        if j: cells.append(f'<TD PORT="g{j}" FIXEDSIZE="TRUE" WIDTH="{G}" HEIGHT="{H}"></TD>')
        cells.append(f'<TD PORT="m{j}" FIXEDSIZE="TRUE" WIDTH="{W}" HEIGHT="{H}"></TD>')
    dot.append(f'b{b}[label=<<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0" CELLPADDING="0"><TR>{"".join(cells)}</TR></TABLE>>];')
def tport(p):
    b, j = bloc[p[0]]
    if len(p) == 2:
        b2, j2 = bloc[p[1]]; return f'b{b}:g{max(j, j2)}:s'
    return f'b{b}:m{j}:s'
def anee(k):
    x = an(span(k, 'Naissance')); return int(x[-4:]) if x else 9999
base_dot = list(dot)
def mise_en_page(ordre):
    """ordre : {numéro de famille: enfants dans l'ordre gauche→droite}. Renvoie positions et longueur totale des traits."""
    global HT
    d = list(base_dot)
    for n in sorted(range(len(FAM)), key=lambda n: min([anee(x) for x in FAM[n][1]] or [9999])):
        p, c, m = FAM[n]
        if not p: continue
        for x in ordre.get(n, sorted(c, key=anee)):
            b, j = bloc[x]; d.append(f'{tport(p)} -> b{b}:m{j}:n;')
    d.append('}')
    out = subprocess.run(['dot', '-Tplain'], input='\n'.join(d), capture_output=True, text=True, check=True).stdout
    pos = {}
    for line in out.splitlines():
        t = line.split()
        if t[0] == 'graph': HT = float(t[3])*72
        if t[0] == 'node':
            b = int(t[1][1:]); cx, cy = float(t[2])*72, float(t[3])*72
            n = len(blocs[b]); larg = n*W+(n-1)*G
            pos[b] = (round(cx-larg/2, 1), round(HT-cy-H/2, 1), larg)
    xy = {k: (pos[b][0]+j*(W+G), pos[b][1]) for k, (b, j) in bloc.items()}
    cout = 0
    for p, c, m in FAM:
        if p and c:
            ax = sum(xy[q][0]+W/2 for q in p)/len(p)
            cout += sum(abs(ax-(xy[x][0]+W/2)) for x in c)
    return pos, xy, cout
# optimisation : on déplace chaque enfant dans sa fratrie tant que la longueur totale des traits diminue
ORDRE = {n: sorted(f[1], key=anee) for n, f in enumerate(FAM) if f[0] and len(f[1]) > 1}
pos, XY, meilleur = mise_en_page(ORDRE)
amelio = True
while amelio:
    amelio = False
    for n in ORDRE:
        if LIGNEE and time.time()-T0 > 8: break
        for x in list(ORDRE[n]):
            for ii in range(len(ORDRE[n])):
                essai = [y for y in ORDRE[n] if y != x]; essai.insert(ii, x)
                if essai == ORDRE[n]: continue
                r = mise_en_page({**ORDRE, n: essai})
                if r[2] < meilleur-1:
                    ORDRE[n], (pos, XY, meilleur), amelio = essai, r, True
print('longueur des traits', round(meilleur))

COUL = ['#7a4fb0', '#23805a', '#1f6fb2', '#c8621b', '#0f8f9c', '#b0396b', '#6b7a1f', '#9a5b2a']
fams = sorted([n for n, f in enumerate(FAM) if f[1] and f[0]], key=lambda n: (XY[FAM[n][1][0]][1], XY[FAM[n][1][0]][0]))
coul = {n: COUL[j % len(COUL)] for j, n in enumerate(fams)}
de = {x: n for n in fams for x in FAM[n][1]}
esc = lambda t: html.escape(t, quote=False)
def txt(x, y, t, s, extra=''):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{s}"{extra}>{esc(t)}</text>'

fond, liens, boites = [], [], []
SOUS = {q for p, _, _ in FAM if len(p) == 2 and abs(XY[p[0]][0]-XY[p[1]][0]) > W+G+1 for q in blocs[bloc[p[0]][0]]}
# panneaux des fratries
for n in fams:
    p, c, _ = FAM[n]
    if len(c) < 2: continue
    cases = {}
    for x in c:
        bl = blocs[bloc[x][0]]
        for q in ([x] if any(de.get(o, n) != n for o in bl) else bl): cases[q] = 1
    rangs = {}
    for q in cases: rangs.setdefault(XY[q][1], []).append(q)
    for y, l in rangs.items():
        rang = sorted([q for q in K if XY[q][1] == y], key=lambda q: XY[q][0])
        runs = [[]]
        for q in rang:
            if q in l: runs[-1].append(q)
            elif runs[-1]: runs.append([])
        for r in runs:
            if not r: continue
            x1, x2 = XY[r[0]][0]-18, XY[r[-1]][0]+W+18
            fond.append(f'<rect x="{x1:.1f}" y="{y-20:.1f}" width="{x2-x1:.1f}" height="{H+(72 if any(q in r for q in SOUS) else 54)}" rx="18" style="fill:{coul[n]};opacity:.11"/>')
# mariages
ancre = {}
nb = {k: len(adj[k]) for k in K}
rang_m = {}
for k in K:
    for j, (_, o, n) in enumerate(sorted(adj[k])): rang_m[(k, n)] = j+1
# parents dont le mariage n'est pas connu : trait en pointillés, sans date
LIBRES = [{'ro', 'emm'}, {'gi', 'cmar'}, {'ga', 'lr'}]
dessous = {}
for n, (p, c, m) in enumerate(FAM):
    if len(p) == 1:
        x, y = XY[p[0]]; ancre[n] = (x+W/2, y+H)
        continue
    if len(p) != 2: continue
    u, v = sorted(p, key=lambda k: XY[k][0]); (xu, y), (xv, _) = XY[u], XY[v]
    remar = next((k for k in p if nb[k] > 1 and sur[k]), None)
    libre = set(p) in LIBRES
    cl = 'mar lib' if libre else 'mar'
    date = '' if m in ('', '?') else m
    if xv-xu-W <= G+1:
        mx, my = xu+W+G/2, y+H/2
        liens.append(f'<path class="{cl}" d="M{xu+W:.1f} {my:.1f}H{xv:.1f}"/>')
        ancre[n] = (mx, my); ly = my-10; by = my-36
    else:  # époux non voisins : le trait passe sous les cases
        j = dessous.get((bloc[u][0]), 0); dessous[bloc[u][0]] = j+1
        my = y+H+14+j*14
        liens.append(f'<path class="{cl}" d="M{xu+W-24-j*20:.1f} {y+H}V{my:.1f}H{xv+24+j*20:.1f}V{y+H}"/>')
        mx = xv+24; ancre[n] = (mx, my); mx = xv-G/2; ly = y+H/2-10; by = y+H/2-36
    if date: liens.append(txt(mx, ly, date, 13, ' font-weight="700"'))
    elif not libre and any(nb[k] > 1 for k in p): liens.append(txt(mx, ly-14, 'date à', 12)+txt(mx, ly, 'trouver', 12))
    if not date and not libre and any(nb[k] > 1 for k in p): by -= 14
    if remar:
        liens.append(f'<circle cx="{mx:.1f}" cy="{by:.1f}" r="11" style="fill:var(--ink)"/>'+txt(mx, by+4.5, str(rang_m[(remar, n)]), 13, ' font-weight="800" style="fill:var(--card)"'))
# filiation : un trait par couple, à la couleur de la fratrie
bus = {}
for n in fams:
    p, c, _ = FAM[n]
    px, py = ancre[n]
    groupes = {}
    for x in c: groupes.setdefault(XY[x][1], []).append(XY[x][0]+W/2)
    for y, xs in groupes.items(): bus.setdefault(y, []).append((min(xs+[px]), max(xs+[px]), n, px, py, xs))
for y, l in bus.items():
    niveaux = []
    for g1, d1, n, px, py, xs in sorted(l):
        for j, fin in enumerate(niveaux):
            if g1 > fin+12: niveaux[j] = d1; break
        else: j = len(niveaux); niveaux.append(d1)
        yb = y-34-(j % 7)*15
        liens.append(f'<path class="ln" style="stroke:{coul[n]}" d="M{px:.1f} {py:.1f}V{yb:.1f}M{g1:.1f} {yb:.1f}H{d1:.1f}'+''.join(f'M{v:.1f} {yb:.1f}V{y}' for v in xs)+'"/>')
        liens.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="5" style="fill:{coul[n]}"/>')
# cases
ST = {'V': 'var(--V)', 'P': '#c2410c'}
def rond(s):  # plein = vérifié, vide = connu par la famille
    return f'r="5.5" style="fill:{ST[s]}"' if s in ST else 'r="4.5" style="fill:var(--card);stroke:var(--V);stroke-width:2.2"'
boxes = []
for q, k in enumerate(K):
    x, y = XY[k]; pre, pat, et = parts(k); c = coul[de[k]] if k in de else '#8a857b'
    bord = 'stroke:#d4a106;stroke-width:5' if LIGNEE and k in lign else f'stroke:{c};stroke-width:2'
    t = [f'<rect class="bx" data-b="{q}" x="{x:.1f}" y="{y:.1f}" width="{W}" height="{H}" rx="10" style="{bord}"/>',
         f'<circle cx="{x+W-12:.1f}" cy="{y+12:.1f}" {rond(F[q][0])}/>']
    def fit(s, base): return min(base, round((W-18)/(max(len(s), 1)*.6), 1))
    X = x+W/2
    if pat:
        t.append(txt(X, y+32, pre+('' if pat else et), fit(pre, 16), ' font-weight="600"'))
        t.append(txt(X, y+54, pat+et, fit(pat+et, 16), f' font-weight="800" style="fill:{c}"'))
    else:
        t.append(txt(X, y+44, pre+et, fit(pre+et, 16), ' font-weight="700"'))
    t.append(txt(X, y+78, dates(k), 13.5, ' style="fill:var(--mut)"'))
    boites.append(''.join(t)); boxes.append([round(x, 1), y, W, H])
if LIGNEE:  # cases alignées sur la liste complète des personnes ; les autres : hors cadre
    pl = {k: boxes[q] for q, k in enumerate(K)}
    boxes_f = [pl.get(k, [-99999, -99999, 0, 0]) for k in D['keys']]
else: boxes_f = boxes
x0 = min(b[0] for b in boxes)-60; y0 = min(b[1] for b in boxes)-60
boite = [x0, y0, max(b[0]+W for b in boxes)+60-x0, max(b[1]+H for b in boxes)+80-y0]
if LIGNEE:
    SORTIE.parent.mkdir(exist_ok=True)
    SORTIE.write_text(json.dumps({'sig': SIG, 'anc': len(direct)-1, 'desc': len(desc), 'svg': ''.join(fond+liens+boites), 'boxes': boxes_f, 'box': boite}, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(RACINE, len(boxes), 'cases'); sys.exit(0)
D['svg'] = ''.join(fond+liens+boites); D['boxes'] = boxes_f; D['box'] = boite
for k in ('svgL', 'boxesL', 'boxL'): D.pop(k, None)
(ICI/'arbre.js').write_text(a[:i]+json.dumps(D, ensure_ascii=False)+code, encoding='utf-8')
print(len(boxes), 'cases', D['box'], 'blocs', len(blocs))
ov = [(K[m], K[n]) for m, p in enumerate(boxes) for n, q in enumerate(boxes) if m < n and abs(p[0]-q[0]) < W and abs(p[1]-q[1]) < H]
print('chevauchements', ov)
# une lignée par personne (2 processus en parallèle ; seules celles qui ont changé sont redessinées)
from concurrent.futures import ThreadPoolExecutor
def une(k): return subprocess.run([sys.executable, __file__, 'lignee', k], capture_output=True, text=True)
with ThreadPoolExecutor(2) as ex:
    res = list(ex.map(une, D['keys']))
bad = [(k, r.stderr[-300:]) for k, r in zip(D['keys'], res) if r.returncode]
print('lignées :', len(D['keys'])-len(bad), 'ok', 'erreurs', bad[:3])
