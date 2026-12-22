# 港・空港用の自作メッシュ（三角形スープ）と .mesh / .phys の書き出し
import math, struct, numpy as np

class Soup:
    def __init__(s): s.P = []; s.C = []
    def tri(s, a, b, c, col, want=None):
        a, b, c = np.asarray(a, float), np.asarray(b, float), np.asarray(c, float)
        n = np.cross(c - a, b - a)  # Stormworks の表＝(c−a)×(b−a)
        if np.dot(n, n) < 1e-12: return
        if want is not None and np.dot(n, want) < 0: b, c = c, b
        s.P.append(np.stack([a, b, c])); s.C.append(col)
    def quad(s, p0, p1, p2, p3, col, want):
        s.tri(p0, p1, p2, col, want); s.tri(p0, p2, p3, col, want)
    def add(s, o):
        s.P += o.P; s.C += o.C; return s
    def ntri(s): return len(s.P)
    def xform(s, phi=0.0, t=(0, 0, 0), scale=1.0):
        c, sn = math.cos(phi), math.sin(phi); o = Soup()
        for T, col in zip(s.P, s.C):
            q = T * scale
            x = q[:, 0] * c - q[:, 2] * sn; z = q[:, 0] * sn + q[:, 2] * c
            o.P.append(np.stack([x + t[0], q[:, 1] + t[1], z + t[2]], 1)); o.C.append(col)
        return o
    def arrays(s):
        if not s.P: return np.zeros((0, 3, 3)), np.zeros((0, 3), np.uint8)
        return np.array(s.P), np.array(s.C, np.uint8)

# ---- 部品 ----
def box(S, x0, x1, y0, y1, z0, z1, col, faces='tbnsew', colTop=None):
    c = [(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2]
    v = lambda x, y, z: (x, y, z)
    if 't' in faces: S.quad(v(x0, y1, z0), v(x1, y1, z0), v(x1, y1, z1), v(x0, y1, z1), colTop or col, (0, 1, 0))
    if 'b' in faces: S.quad(v(x0, y0, z0), v(x1, y0, z0), v(x1, y0, z1), v(x0, y0, z1), col, (0, -1, 0))
    if 'n' in faces: S.quad(v(x0, y0, z1), v(x1, y0, z1), v(x1, y1, z1), v(x0, y1, z1), col, (0, 0, 1))
    if 's' in faces: S.quad(v(x0, y0, z0), v(x1, y0, z0), v(x1, y1, z0), v(x0, y1, z0), col, (0, 0, -1))
    if 'e' in faces: S.quad(v(x1, y0, z0), v(x1, y0, z1), v(x1, y1, z1), v(x1, y1, z0), col, (1, 0, 0))
    if 'w' in faces: S.quad(v(x0, y0, z0), v(x0, y0, z1), v(x0, y1, z1), v(x0, y1, z0), col, (-1, 0, 0))

def obox(S, cx, cz, hw, hd, y0, y1, phi, col, colTop=None, faces='tbnsew'):
    T = Soup(); box(T, -hw, hw, y0, y1, -hd, hd, col, faces, colTop); S.add(T.xform(phi, (cx, 0, cz)))

def beam(S, a, b, w, col, h=None):
    # 断面 w×(h or w) の角材を a→b に
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = np.linalg.norm(d)
    if L < 1e-6: return
    d /= L; up = np.array([0, 1, 0]) if abs(d[1]) < 0.9 else np.array([1, 0, 0])
    u = np.cross(d, up); u /= np.linalg.norm(u); v = np.cross(u, d); h = h or w
    cs = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    ring = lambda p: [p + u * (w / 2) * i + v * (h / 2) * j for i, j in cs]
    A, B = ring(a), ring(b)
    for k in range(4):
        m = (A[k] + A[(k + 1) % 4]) / 2 - a
        S.quad(A[k], A[(k + 1) % 4], B[(k + 1) % 4], B[k], col, m)
    S.quad(*A, col, -d); S.quad(*B, col, d)

def cyl(S, cx, cz, r, y0, y1, col, seg=16, top=True, colTop=None, r1=None, bottom=False):
    r1 = r if r1 is None else r1
    for k in range(seg):
        a0, a1 = 2 * math.pi * k / seg, 2 * math.pi * (k + 1) / seg
        p = lambda a, y, rr: (cx + rr * math.cos(a), y, cz + rr * math.sin(a))
        am = (a0 + a1) / 2
        S.quad(p(a0, y0, r), p(a1, y0, r), p(a1, y1, r1), p(a0, y1, r1), col, (math.cos(am), 0.2 * (r - r1), math.sin(am)))
        if top and r1 > 0: S.tri((cx, y1, cz), p(a0, y1, r1), p(a1, y1, r1), colTop or col, (0, 1, 0))
        if bottom: S.tri((cx, y0, cz), p(a0, y0, r), p(a1, y0, r), col, (0, -1, 0))

def prism(S, poly, y0, y1, col, colTop=None, top=True, bottom=False):
    # poly：xz の多角形（凸でなくてもよい・耳切り）
    P = [tuple(p) for p in poly]
    n = len(P)
    area = sum(P[i][0] * P[(i + 1) % n][1] - P[(i + 1) % n][0] * P[i][1] for i in range(n)) / 2
    cen = np.mean(P, 0)
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]
        nx, nz = (b[1] - a[1]), -(b[0] - a[0])
        if area < 0: nx, nz = -nx, -nz
        S.quad((a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1]), col, (nx, 0, nz))
    if top or bottom:
        for (a, b, c) in earclip(P):
            if top: S.tri((a[0], y1, a[1]), (b[0], y1, b[1]), (c[0], y1, c[1]), colTop or col, (0, 1, 0))
            if bottom: S.tri((a[0], y0, a[1]), (b[0], y0, b[1]), (c[0], y0, c[1]), col, (0, -1, 0))

def earclip(P):
    P = list(P); out = []
    area = sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))
    if area < 0: P = P[::-1]
    idx = list(range(len(P)))
    def inside(p, a, b, c):
        d = lambda u, v, w: (v[0] - u[0]) * (w[1] - u[1]) - (v[1] - u[1]) * (w[0] - u[0])
        return d(a, b, p) >= 0 and d(b, c, p) >= 0 and d(c, a, p) >= 0
    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1; ok = False
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = P[i0], P[i1], P[i2]
            if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) <= 1e-9: continue
            if any(inside(P[j], a, b, c) for j in idx if j not in (i0, i1, i2)): continue
            out.append((a, b, c)); idx.pop(k); ok = True; break
        if not ok: break
    if len(idx) == 3: out.append(tuple(P[i] for i in idx))
    return out

# ---- 書き出し ----
def write_mesh(P, C, path):
    nv = len(P) * 3
    assert nv <= 65520, nv
    N = np.cross(P[:, 2] - P[:, 0], P[:, 1] - P[:, 0]); N /= (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)
    b = bytearray(); b += b'mesh'; b += struct.pack('<HHHHH', 7, 1, nv, 0x13, 0)
    V = P.reshape(-1, 3).astype('<f4'); Cv = np.repeat(C, 3, 0); Nv = np.repeat(N, 3, 0).astype('<f4')
    rec = np.zeros(nv, dtype=[('p', '<f4', 3), ('c', 'u1', 4), ('n', '<f4', 3)])
    rec['p'] = V; rec['c'][:, :3] = Cv; rec['c'][:, 3] = 255; rec['n'] = Nv
    b += rec.tobytes(); b += struct.pack('<I', nv); b += np.arange(nv, dtype='<u2').tobytes()
    b += struct.pack('<H', 1); b += struct.pack('<IIHH', 0, nv, 0, 0)
    mn, mx = V.min(0), V.max(0); b += struct.pack('<6f', *mn, *mx)
    b += struct.pack('<HH', 0, 3) + b'ID1' + struct.pack('<3f', 1, 1, 1) + struct.pack('<H', 0)
    open(path, 'wb').write(bytes(b))

def write_meshes(S, base):
    P, C = S.arrays(); per = 65520 // 3; files = []
    for k, t0 in enumerate(range(0, len(P), per)):
        f = f'{base}_{k}.mesh'; write_mesh(P[t0:t0 + per], C[t0:t0 + per], f); files.append(f)
    return files

def _clip(poly, ax, val, below):
    out = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        ia = a[ax] <= val if below else a[ax] >= val; ib = b[ax] <= val if below else b[ax] >= val
        if ia: out.append(a)
        if ia != ib:
            t = (val - a[ax]) / (b[ax] - a[ax]); out.append([a[q] + (b[q] - a[q]) * t for q in range(3)])
    return out

def write_phys(S, path, cell=128):
    P, _ = S.arrays()
    if not len(P): return False
    mnx, mnz = P[:, :, 0].min(), P[:, :, 2].min(); origin = [mnx, 24 - cell * 100, mnz]; parts = {}
    for tri in P:
        tri = tri.tolist(); r = []
        for a in range(3):
            lo = min(v[a] for v in tri); hi = max(v[a] for v in tri)
            i0 = math.floor((lo - origin[a]) / cell); i1 = max(i0 + 1, math.ceil((hi - origin[a]) / cell - 1e-9)); r.append((i0, i1))
        for i in range(*r[0]):
            for j in range(*r[1]):
                for k in range(*r[2]):
                    poly = tri
                    for ax, idd in ((0, i), (1, j), (2, k)):
                        a = origin[ax] + idd * cell
                        if poly: poly = _clip(poly, ax, a, False)
                        if poly: poly = _clip(poly, ax, a + cell, True)
                    if len(poly) < 3: continue
                    arr = parts.setdefault((i, j, k), [])
                    for q in range(1, len(poly) - 1):
                        A, B, Cc = np.array(poly[0]), np.array(poly[q]), np.array(poly[q + 1])
                        if np.linalg.norm(np.cross(B - A, Cc - A)) ** 2 < 1e-10: continue
                        arr += [A, B, Cc]
    lst = []
    lim = 65535 - 65535 % 3
    for arr in parts.values():
        for s in range(0, len(arr), lim):
            if arr[s:s + lim]: lst.append(arr[s:s + lim])
    b = bytearray(b'phys') + struct.pack('<HH', 2, len(lst))
    for c in lst:
        b += struct.pack('<H', len(c)); b += np.array(c, '<f4').tobytes(); b += struct.pack('<H', 0)
    open(path, 'wb').write(bytes(b)); return True
