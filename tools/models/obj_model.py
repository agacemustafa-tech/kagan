# Generic OBJ object -> game model JSON (int16 pos/normal, uint16 uv, uint16 indices), like kz_model.py.
# usage: obj_model.py <obj> <object name> <colour texture> <JS const name> <out.js>
# Nose must point to -x in the OBJ. Prints nozzle (engine glow) positions in sprite units for noz3d/nozY3d/nozR3d.
import sys, json, base64, struct, io
import numpy as np
from PIL import Image
obj, objname, col, var, out = sys.argv[1:6]

def mat_for(m, main):  # [textured, r,g,b, spec, shininess, emissive]
    n = m.lower()
    if m == main: return 'body', [1, 1, 1, 1, 1.1, 45, 0]
    if 'glow' in n or 'light' in n: return 'light', [0, 1.0, 0.62, 0.32, 0.5, 20, 1]
    if 'glass' in n: return 'glass', [0, 0.10, 0.11, 0.13, 1.8, 90, 0]
    if 'black_full' in n: return 'intake', [0, 0.04, 0.04, 0.045, 0.2, 10, 0]
    if 'black' in n: return 'engine', [0, 0.09, 0.09, 0.10, 0.3, 20, 0]
    return 'nozzle', [0, 0.30, 0.30, 0.31, 0.9, 30, 0]

V, T, N = [], [], []; faces = {}; on = False; mtl = None; main = None
for l in open(obj):
    t = l.split()
    if not t: continue
    if t[0] == 'o': on = t[1] == objname
    elif t[0] == 'v': V.append([float(x) for x in t[1:4]])
    elif t[0] == 'vt': T.append([float(x) for x in t[1:3]])
    elif t[0] == 'vn': N.append([float(x) for x in t[1:4]])
    elif t[0] == 'usemtl': mtl = t[1]
    elif t[0] == 'f' and on:
        idx = [tuple(int(a) - 1 if a else -1 for a in (c.split('/') + ['', ''])[:3]) for c in t[1:]]
        faces.setdefault(mtl, []).extend([idx[0], idx[k], idx[k + 1]] for k in range(1, len(idx) - 1))
V = np.array(V); N = np.array(N)
main = max(faces, key=lambda m: len(faces[m]))  # the textured skin is by far the biggest material
# the upright (parked) variant is used, so drop the landing gear: small connected pieces that reach the ground
def comps(fl):
    par = {}
    def f_(a):
        while par.setdefault(a, a) != a: par[a] = par[par[a]]; a = par[a]
        return a
    for t in fl:
        for c in t[1:]: par[f_(c[0])] = f_(t[0][0])
    g = {}
    for i, t in enumerate(fl): g.setdefault(f_(t[0][0]), []).append(i)
    return g.values()
allv = V[[c[0] for fl in faces.values() for f in fl for c in f]]
yb = allv[:, 1].min(); half0 = np.ptp(allv[:, 0]) / 2; dropped = 0
for m in list(faces):
    keep = []
    for g in comps(faces[m]):
        Q = V[[c[0] for i in g for c in faces[m][i]]]; ys = Q[:, 1]
        if (ys.min() - yb) / half0 < 0.04 and max(np.ptp(Q[:, 0]), np.ptp(Q[:, 2])) / half0 < 0.45 and (m != main or len(g) < 150): dropped += len(g)
        else: keep += [faces[m][i] for i in g]
    faces[m] = keep
faces = {m: fl for m, fl in faces.items() if fl}
print('dropped gear tris', dropped)
used = sorted({c[0] for fl in faces.values() for f in fl for c in f})
P = V[used]
x0, x1 = P[:, 0].min(), P[:, 0].max(); half = (x1 - x0) / 2; xm = (x0 + x1) / 2
zm = (P[:, 2].min() + P[:, 2].max()) / 2; ymin = P[:, 1].min()
def pos(p): return [-(p[2] - zm) / half, (p[1] - ymin) / half, (p[0] - xm) / half]
def nrm(n):
    v = np.array([-n[2], n[1], n[0]]); return v / (np.linalg.norm(v) or 1)
q = lambda v: int(max(-32767, min(32767, round(v * 32767))))
groups = {}
for m, fl in faces.items():
    name, mat = mat_for(m, main)
    groups.setdefault((name, tuple(mat)), []).extend(fl)
geo = bytearray(); parts = []
for (name, mat), fl in sorted(groups.items(), key=lambda g: g[0][0] != 'body'):
    vmap = {}; vb = bytearray(); ib = []
    for f in fl:
        for c in f:
            if c not in vmap:
                vmap[c] = len(vmap)
                p = pos(V[c[0]]); n = nrm(N[c[2]]) if c[2] >= 0 else [0, 1, 0]
                u, v = T[c[1]] if c[1] >= 0 else (0.5, 0.5)
                u = min(max(u, 0), 1); v = min(max(1 - v, 0), 1)
                vb += struct.pack('<hhhhhhHH', *[q(a) for a in p], *[q(a) for a in n], round(u * 65535), round(v * 65535))
            ib.append(vmap[c])
    assert len(vmap) < 65536
    vo = len(geo); geo += vb; io_ = len(geo); geo += struct.pack('<%dH' % len(ib), *ib)
    parts.append({'m': name, 'mat': list(mat), 'vo': vo, 'vc': len(vmap), 'io': io_, 'ic': len(ib)})
def uri(img, fmt, **kw):
    b = io.BytesIO(); img.save(b, fmt, **kw); return 'data:image/%s;base64,' % fmt.lower() + base64.b64encode(b.getvalue()).decode()
c = Image.open(col).convert('RGB').resize((1536, 1536), Image.LANCZOS)
tex = {'col': uri(c, 'JPEG', quality=82), 'nrm': uri(Image.new('RGB', (4, 4), (128, 128, 255)), 'PNG'),
       'spc': uri(Image.new('RGB', (4, 4), (150, 150, 150)), 'PNG')}
d = {'geo': base64.b64encode(bytes(geo)).decode(), 'parts': parts, 'scale': 1, 'tex': tex}
open(out, 'w').write('const ' + var + '=' + json.dumps(d, separators=(',', ':')) + ';')
P2 = np.array([pos(p) for p in P])
print('main material', main, '| parts', [(p['m'], p['vc'], p['ic'] // 3) for p in parts])
print('bounds', P2.min(0).round(3), P2.max(0).round(3), 'bytes', len(open(out).read()))
# nozzles: engine-glow faces, split left/right, in sprite units (1 model unit = 42)
gl = [f for m, fl in faces.items() if mat_for(m, main)[0] == 'light' for f in fl]
if gl:
    G = np.array([pos(V[c[0]]) for f in gl for c in f])
    sides = [G[G[:, 0] < -0.01], G[G[:, 0] > 0.01]] if np.ptp(G[:, 0]) > 0.05 else [G]
    noz = [round(float(s[:, 0].mean()) * 42, 2) for s in sides if len(s)]
    ny = round(float(G[:, 2].max()) * 42, 1); nr = round(float(max(np.ptp(s[:, 1]) for s in sides if len(s))) * 42 / 2, 2)
    print('NOZZLES noz3d', noz, 'nozY3d', ny, 'nozR3d', nr)

# rear-most engine / nozzle geometry: exhaust positions for the afterburner flame (sprite units)
R = [pos(V[c[0]]) for m, fl in faces.items() if mat_for(m, main)[0] in ('nozzle', 'engine') for f in fl for c in f]
R = np.array(R); zt = R[:, 2].max(); B = R[R[:, 2] > zt - 0.06]
sides = [B[B[:, 0] < -0.02], B[B[:, 0] > 0.02]] if np.ptp(B[:, 0]) > 0.08 else [B]
print('EXHAUST noz3d', [round(float(np.median(s[:, 0])) * 42, 2) for s in sides if len(s)], 'nozY3d', round(float(zt) * 42, 1),
      'nozR3d', round(float(max(np.ptp(s[:, 1]) for s in sides if len(s))) * 42 / 2, 2))
