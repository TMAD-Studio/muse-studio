# piece(): parts of the person's example models on this character. Run by build.py inside its namespace, in both styles. The models were read by model_read.py.
import models as _models
from mathutils.kdtree import KDTree as KDTree_
_LIB = {}
def _example_model(name):
    if name not in _LIB:
        F = dict(_models.files(os.path.join(os.path.dirname(HERE), 'model-examples'))); k = next((n for n in F if n.lower() == str(name).strip().lower()), None); _need(k is not None, f'there is no example model {name!r}' + (f'; there are: {", ".join(F)}' if F else '')); M = _models.known(os.path.join(HERE, '.cache', 'models'), F[k]); _need(M is not None, f'the example model {k!r} has not been read yet'); _need('error' not in M, f'the example model {k!r} could not be read: {M.get("error")}'); M['npz'] = np.load(os.path.join(M['dir'], 'model.npz')); _LIB[name] = M
    return _LIB[name]
def _turn(a, b):
    "The shortest turn that brings direction a onto b."
    a, b = _dir(a), _dir(b); v = np.cross(a, b); c = a @ b
    if c < -.9999: return -np.eye(3)
    K = np.array(((0, -v[2], v[1]), (v[2], 0, -v[0]), (-v[1], v[0], 0))); return np.eye(3) + K + K @ K / (1 + c)
def _limb_fit(T_, ga, ca, cb, ra, a0, c0, d, d1, l, l1, R):
    def go(V):
        t = (V - a0) @ d / l; I_ = lambda Q: np.stack([np.interp(t, T_, Q[:, j]) for j in range(3)], 1); g, r0 = np.interp(t, T_, ga)[:, None], np.interp(t, T_, ra)[:, None]; q = V - a0 - np.outer(t * l, d) - I_(ca); r = np.linalg.norm(q, axis=1)[:, None]; g = (g * np.minimum(r, r0) + np.maximum(r - r0, 0)) / np.maximum(r, 1e-6); return c0 + np.outer(t * l1, d1) + I_(cb) + (q * g) @ R.T
    return go
def _fitter(M):
    "Moves points with bone weights from the example's body to this one: bone by bone, each with its own length, direction and thickness."
    if 'fit' in M: return M['fit']
    BN = M['bones']; ix = {b: i for i, b in enumerate(BN)}; J = {k: [np.array(q) for q in v] for k, v in M['joints'].items()}; K = {k: (np.array(v[0], float), np.array(v[1], float)) for k, v in JOINTS.items()}
    if not M['rig']:                                                                          # nothing known but its size
        M['fit'] = lambda V, W: V * (1, 1, LAND['crown'] / 10); return M['fit']
    end = {'upperarm': 'forearm', 'forearm': 'hand', 'thigh': 'shin', 'shin': 'foot'}; hipz, neckz = J['thigh.L'][0][2], J['neck'][0][2]; hipk, neckk = K['thigh.L'][0][2], K['neck'][0][2]; S = RINGS['Torso']; Zk = S[:, 0, 2][::-1]; Wk = np.abs(S[:, :, 0]).max(1)[::-1]; Yk = np.stack([S[:, :, 1].min(1), S[:, :, 1].max(1)], 1)[::-1]; prof = np.array(M['profile']) if 'profile' in M else None; sx = K['upperarm.L'][0][0] / max(J['upperarm.L'][0][0], .1); hx = K['thigh.L'][0][0] / max(J['thigh.L'][0][0], .1)
    def torso(V):
        z = V[:, 2]; t = (z - hipz) / (neckz - hipz); zk = hipk + t * (neckk - hipk)
        if prof is not None: wm, a, b = (np.interp(z, prof[:, 0], prof[:, i]) for i in (1, 2, 3)); wk, c, d = np.interp(zk, Zk, Wk), np.interp(zk, Zk, Yk[:, 0]), np.interp(zk, Zk, Yk[:, 1]); kx = np.clip(wk / np.maximum(wm, .1), .6, 1.6); ky = np.clip((d - c) / np.maximum(b - a, .1), .6, 1.6); hi = _ramp((t - .72) / .2); kx = kx * (1 - hi) + sx * hi; return np.stack([V[:, 0] * kx, (c + d) / 2 + (V[:, 1] - (a + b) / 2) * ky, zk], 1)
        k = hx + (sx - hx) * np.clip(t, 0, 1); return np.stack([V[:, 0] * k, K['hips'][0][1] + (V[:, 1] - J['hips'][0][1]) * k, zk], 1)
    B = np.concatenate([M['npz'][f'{p["id"]}/V'] for p in M['pieces'] if p['kind'] == 'body'] or [np.array([[0, 0, 10.]])]); hm, hk = J['head'][0], K['head'][0]; sh = float(np.clip((LAND['crown'] - hk[2]) / max(B[:, 2].max() - hm[2], .3), .6, 1.6)); parts = {}
    for e in ('.L', '.R'):
        for b, n in end.items():
            if b + e not in J or n + e not in J: continue
            a0, a1, k0, k1 = J[b + e][0], J[n + e][0], K[b + e][0], K[n + e][0]; l, m = np.linalg.norm(a1 - a0), np.linalg.norm(k1 - k0); d = _dir(a1 - a0); R = _turn(a1 - a0, k1 - k0); g = float(np.clip(((FIG.get('fl', 1) if b in ('thigh', 'shin') else 1) * (m / l)) ** .5, .75, 1.35))
            parts[b + e] = lambda V, a0=a0, k0=k0, d=d, R=R, g=g, s=m / l: (lambda q, t: k0 + (d * (t * s)[:, None] + (q - t[:, None] * d) * g) @ R.T)(V - a0, (V - a0) @ d)
        for b, p, g in (('hand', 'forearm', 1.), ('foot', 'shin', 1.)):
            if b + e in J and p + e in J: R = _turn(J[b + e][0] - J[p + e][0], K[b + e][0] - K[p + e][0]) if b == 'hand' else np.eye(3); parts[b + e] = lambda V, a=J[b + e][0], k=K[b + e][0], R=R: k + (V - a) @ R.T
    if _dressed(M):                                                                           # its limbs are known only from what lies closest on them: brought in one even taper to the thickness of these limbs
        X, WB = np.array(BODY['V'], float), OBJ['Body']['wt']; T_ = np.linspace(0, 1, 13); got = {}
        for e in ('.L', '.R'):
            for b, n in end.items():
                k = b + e
                if k not in parts or k not in WB: continue
                a0, d, l = J[k][0], _dir(J[n + e][0] - J[k][0]), np.linalg.norm(J[n + e][0] - J[k][0]); c0, d1, l1 = K[k][0], _dir(K[n + e][0] - K[k][0]), np.linalg.norm(K[n + e][0] - K[k][0]); S_ = [M['npz'][f'{q["id"]}/V'][M['npz'][f'{q["id"]}/W'][:, ix[k]] > .4].astype(float) for q in M['pieces'] if q['kind'] in ('worn', 'body')]; S_ = np.concatenate(S_)
                Y = X[WB[k] > .4]; R = _turn(d, d1)
                def rings(P, o, d, l, near):
                    t = (P - o) @ d / l; out = np.full((13, 4), np.nan)
                    for i, x in enumerate(T_):
                        q = P[np.abs(t - x) < .07]
                        if len(q) < 12: continue
                        q = q - o - np.outer((q - o) @ d, d); m = np.median(q, 0); r = np.linalg.norm(q - m, axis=1)
                        if near: q = q[r <= np.percentile(r, 60)]; m = (q.min(0) + q.max(0)) / 2; r = np.linalg.norm(q - m, axis=1); r = np.percentile(r, 50)
                        else: m = (q.min(0) + q.max(0)) / 2; r = np.percentile(np.linalg.norm(q - m, axis=1), 50)
                        out[i] = (*m, r)
                    ok = np.isfinite(out[:, 0]); return None if ok.sum() < 4 else np.stack([np.interp(T_, T_[ok], out[ok, j]) for j in range(4)], 1)
                A, B_ = rings(S_, a0, d, l, True), rings(Y, c0, d1, l1, False)
                if A is None or B_ is None or A[:, 3].max() > .75: continue
                got[k] = (A, B_, a0, d, l, c0, d1, l1, R)
            for up, lo in (('upperarm', 'forearm'), ('thigh', 'shin')):                        # both halves of a limb in one line that runs on through the joint: no step at knee or elbow
                ks = [b + e for b in (up, lo) if b + e in got]; tt = np.concatenate([T_ + (k == lo + e) for k in ks]) if ks else None
                if not ks: continue
                H_ = np.stack([np.ones(len(tt)), tt, np.maximum(tt - 1, 0)][:1 + len(ks)], 1); q = (tt > .12) & (np.abs(tt - 1) > .1) & (tt < 1.88) if len(ks) > 1 else (tt % 1 > .12) & (tt % 1 < .88); f_ = lambda y: H_ @ np.linalg.lstsq(H_[q], y[q], rcond=None)[0]; AA, BB = (np.concatenate([got[k][i] for k in ks]) for i in (0, 1)); GA, RA = np.clip(f_(BB[:, 3] / np.maximum(AA[:, 3], .03)), .6, 1.4), f_(AA[:, 3]); CA, CB = (np.clip(np.stack([f_(Q[:, j]) for j in range(3)], 1), -.12, .12) for Q in (AA, BB))
                for i, k in enumerate(ks):
                    a0, d, l, c0, d1, l1, R = got[k][2:]; o_ = slice(13 * i, 13 * i + 13); parts[k] = _limb_fit(T_, GA[o_], CA[o_], CB[o_], RA[o_], a0, c0, d, d1, l, l1, R)
    def fit(V, W):
        out = np.zeros_like(V); s = W.sum(1); W = np.where(s[:, None] > 0, W, np.eye(len(BN))[ix['chest']]); t = sum(W[:, ix[b]] for b in ('hips', 'spine', 'chest')); out += torso(V) * t[:, None]; hd = hk + (V - hm) * sh; out += hd * W[:, [ix['head']]]; nz = _ramp((V[:, 2] - neckz) / max(hm[2] - neckz, .1))[:, None]; out += (torso(V) * (1 - nz) + hd * nz) * W[:, [ix['neck']]]
        for b in BN[5:]: w = W[:, [ix[b]]]; out += (parts[b](V) if b in parts else torso(V)) * w if w.any() else 0
        return out
    M['fit'] = fit; return fit
def _dressed(M):
    "A model that shows no bare body of its own: only its clothes say how its layers lie."
    if 'dressed' not in M: BN = M['bones']; t = [BN.index(b) for b in ('hips', 'spine', 'chest')]; M['dressed'] = M['rig'] and sum((M['npz'][f'{q["id"]}/W'][:, t].sum(1) > .55).sum() for q in M['pieces'] if q['kind'] == 'body') < 60
    return M['dressed']
def _hung(M, V, W):
    "Cloth that hangs from the trunk past the hips: 0 to 1."
    t = W[:, [M['bones'].index(b) for b in ('hips', 'spine', 'chest')]].sum(1); return _ramp((t - .4) / .3) * _ramp((M['joints']['thigh.L'][0][2] + .45 - V[:, 2]) / .4)
def _dress(M, V, W):
    "Fits a piece of a dressed model. What hangs goes along with the layer that lies under it, so it neither sinks in nor folds."
    P = _fitter(M)(V, W); h = _hung(M, V, W); low = M['joints']['thigh.L'][0][2] - .15
    if (h > .5).mean() < .15 or not ((V[:, 2] < low) & (h > .5)).any(): return P
    if 'under' not in M:
        A, B = [], []
        for q in M['pieces']:
            if q['kind'] not in ('worn', 'body'): continue
            v, w = (M['npz'][f'{q["id"]}/{k}'].astype(float) for k in 'VW'); u = _hung(M, v, w)
            if ((v[:, 2] < low) & (u > .5)).mean() > .15: continue
            k = np.nonzero((w.sum(1) > .5) & (w[:, [i for i, b in enumerate(M['bones']) if b[:-2] in ('upperarm', 'forearm', 'hand')]].sum(1) < .1))[0]; k = k[::max(1, len(k) // 5000)]; A.append(v[k]); B.append(_fitter(M)(v[k], w[k]) - v[k])
        if not A: M['under'] = None; return P
        A, B = np.concatenate(A), np.concatenate(B); kd = KDTree_(len(A)); [kd.insert(a, i) for i, a in enumerate(A)]; kd.balance(); M['under'] = (kd, B)
    if M['under'] is None: return P
    kd, B = M['under']; w1 = h
    for i in np.nonzero(w1 > 0)[0]: f = kd.find_n(V[i], 80); d = np.array([q[2] for q in f]); g = np.exp(-(d / max(.12, d[0] * 1.2)) ** 2); P[i] = P[i] * (1 - w1[i]) + w1[i] * (V[i] + (B[[q[1] for q in f]] * g[:, None]).sum(0) / g.sum())
    return P
def _together(M, V, P_, tr):
    "All layers at one place move out together, by what the innermost of them needs. So they keep their order, also between pieces."
    if 'push' not in M:
        A, B, N, S = [], [], [], []
        for q in M['pieces']:
            if q['kind'] not in ('worn', 'body'): continue
            v, w = (M['npz'][f'{q["id"]}/{k}'].astype(float) for k in 'VW'); k = np.nonzero(w.sum(1) > .5)[0][::max(1, len(v) // 5000)]; v = v[k]; p = _dress(M, v, w[k])
            for a, x in zip(v, p.tolist()):
                h = tr.find_nearest(x); d = (Vector(x) - h[0]).dot(h[1]); g = .014 - d
                if (Vector(x) - h[0]).length < .4: A.append(a); S.append(min(max(g - .07, 0), .4)); N.append(h[1][:])
        kd = KDTree_(len(A)); [kd.insert(a, i) for i, a in enumerate(A)]; kd.balance(); M['push'] = _evened(kd, A, S, N)
    return _spread(*M['push'], V, P_)
def _evened(kd, A, S, N, r=.20):
    "Each place moves as far as the neediest one near it."
    S, N = np.array(S), np.array(N).reshape(-1, 3); T, Q = S.copy(), N.copy()
    for i, x in enumerate(A):
        f = kd.find_range(x, r); j = np.array([q[1] for q in f]); d = np.array([q[2] for q in f]); T[i] = (S[j] * _ramp(1.8 * (1 - d / r))).max(); n = (N[j] * _ramp(1 - d / r)[:, None]).sum(0); Q[i] = n / (np.linalg.norm(n) + 1e-9)
    return kd, T, Q
def _spread(kd, S, N, V, P_):
    "Moves points by the even average of the places round them: neighbours, also of other layers, go the same way."
    out = P_.copy()
    if not len(S) or not S.any(): return out
    for i, x in enumerate(V.tolist()):
        f = kd.find_n(x, 40)
        if f[0][2] > .25: continue
        j = np.array([q[1] for q in f]); d = np.array([q[2] for q in f]); w = np.exp(-(d / .07) ** 2) + 1e-6; w /= w.sum(); out[i] += (N[j] * (S[j] * w)[:, None]).sum(0) * float(_ramp((.25 - d[0]) / .15))
    return out
def _on_drawn(M, V, P_, W, hair):
    "The drawn head of the anime and cartoon styles has its own form: what sits on the example's head is brought to it by chin, face and crown, then lifted off the skull, layers together."
    H = OBJ['Head']['o'].data; X = np.array([v.co for v in H.vertices]); ix = M['bones'].index('head'); w = W[:, [ix]]
    if 'skull' not in M:
        B = [M['npz'][f'{q["id"]}/V'][M['npz'][f'{q["id"]}/W'][:, ix] > .5].astype(float) for q in M['pieces'] if q['kind'] in ('body', 'face part')]; B = [b for b in B if len(b)]; hr = [M['npz'][f'{q["id"]}/V'] for q in M['pieces'] if q['kind'] == 'hair']
        if not B: M['skull'] = None; return P_
        B = np.concatenate(B); B = B[B[:, 1] < B[:, 1].min() + .45]; top = max([float(h[:, 2].max()) for h in hr] or [10.]); f = X[X[:, 1] < X[:, 1].min() + .45]; g = float(np.clip((X[:, 2].max() + .09 - f[:, 2].min()) / max(top - B[:, 2].min(), .5), .7, 1.5)); kx = float(np.clip(np.abs(X[:, 0]).max() / max(np.abs(B[:, 0]).max(), .2), .9 * g, 1.2 * g)); a = np.array((0, np.percentile(B[:, 1], 2), B[:, 2].min())); b = np.array((0, np.percentile(f[:, 1], 2), f[:, 2].min())); go = lambda V: b + (V - a) * np.array((kx, g, g)); t = BVHTree.FromPolygons(X.tolist(), [tuple(q.vertices) for q in H.polygons]); A, S, N = [], [], []; c = Vector(((0, float(X[:, 1].min() + X[:, 1].max()) / 2, LAND['eye'] + .1)))
        for q in M['pieces']:
            if q['kind'] != 'hair': continue
            v = M['npz'][f'{q["id"]}/V'].astype(float); v = v[v[:, 2] > B[:, 2].min() + .35][::max(1, len(v) // 6000)]
            for x, y in zip(v, go(v).tolist()):
                y = Vector(y); d = (y - c).normalized(); h = t.ray_cast(c + d * 3, -d, 3)
                if h[0] is not None and (e := (h[0] - y).dot(d) + .02) < .45: A.append(x); S.append(max(e, 0)); N.append(d[:])
        kd = KDTree_(len(A)); [kd.insert(x, i) for i, x in enumerate(A)]; kd.balance(); M['skull'] = (go, *_evened(kd, A, S, N))
    if M['skull'] is None: return P_
    go, kd, S, N = M['skull']; return P_ * (1 - w) + _spread(kd, S, N, V, go(V)) * w
_LAID = []                                                                                    # what lies on the body so far: (model, points in the model, points here)
def _above(M, V, P_, L, I, tr):
    "Lifts a piece where the middle of its faces lets something through that lies below: skin, or a piece put on before. What already stood out in the model stays."
    at = np.r_[0, np.cumsum(L.astype(int))]; F = [I[s:e].tolist() for s, e in zip(at, at[1:])]; lo, hi = P_.min(0) - .05, P_.max(0) + .05; Q, meant = [], []; old = BVHTree.FromPolygons(V.tolist(), F); own = None
    for m, a, b in [(None, None, np.array(BODY['V'], float)), *_LAID]:
        k = np.nonzero(((b > lo) & (b < hi)).all(1))[0]; Q.append(b[k]); t = np.zeros(len(k), bool)
        if m is M and len(k):
            own = own or BVHTree.FromPolygons(np.concatenate([M['npz'][f'{q["id"]}/V'] for q in M['pieces'] if q['kind'] == 'body'] or [V]).tolist(), [f.tolist() for f in _body_faces(M)] or F)
            for i, x in enumerate(a[k].tolist()): h = own.find_nearest(x); n = h[1]; t[i] = old.ray_cast(Vector(x) + n * .002, -n, .06)[0] is not None
        meant.append(t)
    Q = np.concatenate(Q); Q = Q[~np.concatenate(meant)]
    if not len(Q): return P_
    P0 = P_
    N = [tr.find_nearest(x)[1] for x in Q.tolist()]
    for _ in range(4):
        b = BVHTree.FromPolygons(P_.tolist(), F); up = np.zeros(len(P_)); to = np.zeros((len(P_), 3)); n_ = 0
        for x, n in zip(Q.tolist(), N):
            h = b.ray_cast(Vector(x) + n * .006, -n, .06)
            if h[0] is None or b.ray_cast(Vector(x) + n * .006, n, .15)[0] is not None: continue             # nothing wrong, or another wall of the piece hides it
            f = F[h[2]]; g = h[3] + .003; w = [i for i in f if up[i] < g]; up[w] = g; to[w] = n[:]; n_ += 1
        if not n_: break
        P_ = P_ + to * up[:, None]
    d = P_ - P0; k = np.linalg.norm(d, axis=1); return P0 + d * np.minimum(1, .06 / np.maximum(k, 1e-9))[:, None]
def _hide(P_, L, I, shoe=False, whole=False):
    "Skin that would come through a dressed model's piece is switched off there, as games do. The piece keeps its own form."
    at = np.r_[0, np.cumsum(L.astype(int))]; b = BVHTree.FromPolygons(P_.tolist(), [I[s:e].tolist() for s, e in zip(at, at[1:])]); X, N = np.array(BODY['V'], float), np.array(BODY['N'], float); ok = np.nonzero(((X > P_.min(0) - .3) & (X < P_.max(0) + .3)).all(1))[0]; o = OBJ['Body']['o']; H, under = [], []; near = set()
    if len(o.data.vertices) < len(X): return
    for i in ok:
        x, n = Vector(X[i]), Vector(N[i])
        out_, in_ = b.ray_cast(x + n * .004, n, .25), b.ray_cast(x + n * .004, -n, .32)            # a skirt may hang outside of the stocking: what counts is which layer is nearer
        if in_[0] is not None or out_[0] is not None: near.add(int(i))
        if in_[0] is not None and (out_[0] is None or in_[3] < out_[3]): H.append(int(i))
        elif whole and out_[0] is not None and out_[3] < .09: under.append(int(i))
    if under:                                                                                 # skin right under it would come through at a bent knee; a border along the hem stays
        c = np.zeros(len(X), bool); c[under + H] = True; ed = np.array([e.vertices[:] for e in o.data.edges]); ed = ed[(ed < len(X)).all(1)]
        for _ in range(3): bad = ed[~c[ed].all(1)].ravel(); c = c.copy(); c[bad] = False
        H = sorted(set(H) | set(np.nonzero(c)[0].tolist()))
    t_ = BODY['tag']; ft = [int(i) for i in np.nonzero(t_ == 'Foot')[0]]; shoe = shoe or (len(ft) > 0 and sum(i in near for i in ft) > .5 * len(ft))      # boots and stockings in one piece
    if shoe:                                                                                   # the shoe of a dressed model takes the place of the foot
        t = BODY['tag']; z = P_[:, 2].max() if P_[:, 2].max() < 4 else X[ft, 2].max() + .1; sd = [e for e in (1, -1) if (P_[:, 0] * e > .1).sum() > 30]; H += [int(i) for i in np.nonzero((t == 'Foot') & (X[:, 2] < z - .05))[0] if (1 if X[i, 0] > 0 else -1) in sd]
    if not H: return
    g = o.vertex_groups.get('Hidden') or o.vertex_groups.new(name='Hidden'); g.add(H, 1., 'REPLACE')
    if not o.modifiers.get('Hidden'): m = o.modifiers.new('Hidden', 'MASK'); m.vertex_group = 'Hidden'; m.invert_vertex_group = True; m.threshold = .5; o.modifiers.move(len(o.modifiers) - 1, 0)
def _closed(M, V, L, I):
    "Whether a shoe hides the whole foot of its own model."
    at = np.r_[0, np.cumsum(L.astype(int))]; b = BVHTree.FromPolygons(V.tolist(), [I[s:e].tolist() for s, e in zip(at, at[1:])]); f = [i for i, n in enumerate(M['bones']) if n.startswith('foot')]; B = [M['npz'][f'{q["id"]}/V'][M['npz'][f'{q["id"]}/W'][:, f].sum(1) > .6] for q in M['pieces'] if q['kind'] == 'body']; B = np.concatenate(B).astype(float) if B else np.zeros((0, 3))
    if len(B) < 20: return True                                                                # its foot was left out because the shoe hides it
    B = B[(B[:, 2] < .7) & (B[:, 1] < np.median(B[:, 1]))][::max(1, len(B) // 400)]; c = np.array([B[(B[:, 0] > 0) == (x > 0)].mean(0) for x in (1, -1)]); c = np.where(B[:, :1] > 0, c[0], c[1]); d = B - c; return np.mean([b.ray_cast(Vector(p), Vector(q).normalized(), .5)[0] is not None for p, q in zip(B - d * .15, d)]) > .85
def _tuck(P_, L, I, closed=False, alone=False):
    "Feet differ: what of the foot would come through a shoe is drawn in under it, with the stocking on it."
    at = np.r_[0, np.cumsum(L.astype(int))]; b = BVHTree.FromPolygons(P_.tolist(), [I[s:e].tolist() for s, e in zip(at, at[1:])]); X, N = np.array(BODY['V'], float), np.array(BODY['N'], float); lo, hi = P_.min(0) - .1, P_.max(0) + .1; ok = np.nonzero(((X > lo) & (X < hi)).all(1))[0]; cov = BODY['cover']; need = np.zeros(len(X))
    foot = np.zeros_like(X)
    if closed:                                                                                 # nobody sees it: smaller all round
        for e in (1, -1):
            j = np.nonzero((X[:, 2] < 1.0) & (X[:, 0] * e > 0))[0]
            if not len(j): continue
            y = X[j, 1]; T = np.linspace(y.min(), y.max(), 24); C = np.array([X[j][np.abs(y - t) < .09].mean(0) if (np.abs(y - t) < .09).any() else X[j].mean(0) for t in T]); c = np.stack([np.interp(y, T, C[:, k]) for k in range(3)], 1); c[:, 1] = y.max() - (y.max() - y) * .86; foot[j] = (c - X[j]) * np.array((.34, 1, .34)) * _ramp((1.0 - X[j, 2]) / .45)[:, None]
        ok = []
    for i in ok:
        x, n = Vector(X[i]), Vector(N[i]); o = x + n * float(cov[i])
        if b.ray_cast(o, n, .2)[0] is None and (h := b.ray_cast(o, -n, .11))[0] is not None: need[i] = h[3] + .014
    if not need.any() and not foot.any(): return P_
    F = [] if closed else [f for f in BODY['F'] if need[list(f)].any() or X[list(f), 2].max() < hi[2]]; a = np.concatenate([np.array(f) for f in F] or [np.zeros(0, int)]); c = np.concatenate([np.roll(np.array(f), -1) for f in F] or [np.zeros(0, int)]); a, c = np.r_[a, c], np.r_[c, a]; k = np.bincount(a, minlength=len(X)) + 1e-9; s = need.copy()
    for _ in range(6): s = np.maximum(need, .85 * np.bincount(a, s[c], len(X)) / k)
    D = foot if closed else -N * s[:, None]; s = np.linalg.norm(D, axis=1); me = OBJ['Body']['o'].data; n_ = len(me.vertices); co = np.empty(n_ * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    if n_ > len(X) or not np.allclose(co, X[:n_], atol=2e-3): return P_                            # the skin was changed by something else: leave it
    me.vertices.foreach_set('co', (co + D[:n_]).ravel()); me.update(); BODY['V'] = type(BODY['V'])(X + D) if isinstance(BODY['V'], list) else X + D
    kd = KDTree_(int((s > 1e-4).sum())); J_ = np.nonzero(s > 1e-4)[0]; [kd.insert(X[j], int(j)) for j in J_]; kd.balance()
    for q, (m, v0, v) in enumerate([] if alone else _LAID):
        o = next((o['o'] for o in OBJ.values() if o['o'].type == 'MESH' and len(o['o'].data.vertices) == len(v) and o.get('laid') == q), None); z = np.nonzero(((v > lo) & (v < hi)).all(1))[0]
        if o is None or not len(z): continue
        v = v.copy(); 
        for i in z:
            _, j, d = kd.find(v[i])
            if d < .12: v[i] += D[j]
        o.data.vertices.foreach_set('co', v.ravel()); o.data.update(); _LAID[q] = (m, v0, v)
    return P_
def _body_faces(M):
    o = 0
    for q in M['pieces']:
        if q['kind'] != 'body': continue
        i = f'{q["id"]}/'; a = np.r_[0, np.cumsum(M['npz'][i + 'L'].astype(int))]; I = M['npz'][i + 'I'].astype(int) + o; o += len(M['npz'][i + 'V'])
        for s, e in zip(a, a[1:]): yield I[s:e]
def _ramp(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def _example_mat(M, i, color, name):
    n = _Net('Real ' + name); m = M['materials'][i] if i >= 0 else dict(color=(.6, .6, .6), metal=0., rough=.6); D = M['dir']
    def tex(f, data=False):
        if n.uv is None: n.uv = n.N.new('ShaderNodeUVMap'); n.uv.uv_map = 'UVMap'
        t = n.N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(D, f), check_existing=True); t.image.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; n.L.new(n.uv.outputs[0], t.inputs[0]); return t
    base = tuple(m['color']); t = tex(m['pic']) if m.get('pic') else None; c = t.outputs[0] if t else base
    if color is not None:                                                                    # the shades of its picture, in the new colour
        c0 = np.maximum(np.array(base), 0) @ (.21, .72, .07)
        if t: g = n.N.new('ShaderNodeRGBToBW'); n.L.new(c, g.inputs[0]); v = n.span(g.outputs[0], 0, max(2.2 * float(c0), .02), .05, 2.2); k = n.N.new('ShaderNodeCombineColor'); [n.L.new(v, k.inputs[j]) for j in range(3)]; c = n.mix(k.outputs[0], tuple(color), 1., 'MULTIPLY')
        else: c = tuple(color)
    n.put('Base Color', c); n.put('Metallic', tex(m['metal_pic'], True).outputs[0] if m.get('metal_pic') else m['metal']); n.put('Roughness', n.math('MAXIMUM', tex(m['rough_pic'], True).outputs[0], .12) if m.get('rough_pic') else max(m['rough'], .12))
    if m.get('normal'): x = n.N.new('ShaderNodeNormalMap'); x.uv_map = 'UVMap'; n.L.new(tex(m['normal'], True).outputs[0], x.inputs['Color']); n.put('Normal', x.outputs[0])
    if m.get('alpha'): a = tex(m['alpha'], m['alpha_from'] == 'Color'); n.put('Alpha', a.outputs[m['alpha_from']]); n.m.surface_render_method = 'DITHERED'; n.m.use_transparent_shadow = True
    elif m.get('see', 1) < 1: n.put('Alpha', m['see']); n.m.surface_render_method = 'BLENDED'
    return n.m
def piece(model, part, name=None, color=None, size=1.0, bone=None, move=(0, 0, 0)):
    "A piece of one of the person's example models, fitted to this body. bone: for a stiff thing that hangs on one bone. move: a small shift to her left, back, up."
    _need('Torso' in RINGS, 'the body comes first'); _need(.3 <= size <= 3, 'size is .3 to 3'); M = _example_model(model); want = re.sub(r'\s+', ' ', str(part)).strip().lower(); P = [p for p in M['pieces'] if p['name'].lower() == want]; _need(P, f'{model!r} has no piece {part!r}; there are: {", ".join(p["name"] for p in M["pieces"][:40])}'); p = P[0]; Z = M['npz']; V, L, I, U, mi, W = (Z[f'{p["id"]}/{k}'] for k in 'VLIUMW'); V, W = V.astype(float), W.astype(float); _need(len(L) < 250000, f'{part!r} is too heavy: {len(L)} faces'); n = name or p['name']; _need(bone is None or bone in JOINTS, f'bone={bone!r}: use one of {", ".join(JOINTS)}'); BN = M['bones']
    if not M['rig'] or not W.any():                                                            # no weights: those of the skin that is nearest once it is in place
        P_ = V * (1, 1, LAND['crown'] / 10)
        if p['kind'] == 'hair' or p['lo'][2] > 8.9: W = np.tile(np.eye(len(BN))[BN.index('head')], (len(V), 1)); sk = [q for q in M['pieces'] if q['kind'] == 'body']; P_ = V if not sk else V + (0, float(np.mean([v.co.y for v in OBJ['Head']['o'].data.vertices])) - float(np.mean((lambda B: B[B[:, 2] > 8.9, 1])(np.concatenate([Z[f'{q["id"]}/V'] for q in sk])) if sk else 0)), 0)
        else: W = None
    else: P_ = _dress(M, V, W) if _dressed(M) and p['kind'] != 'hair' else _fitter(M)(V, W); P_ = _on_drawn(M, V, P_, W, p['kind'] == 'hair') if 'Head' in OBJ and not REAL.get('on') and W[:, BN.index('head')].any() else P_
    c = (P_.min(0) + P_.max(0)) / 2; P_ = c + (P_ - c) * size + np.array(move, float)
    if (p['kind'] == 'worn' or p['kind'] == 'body' and _dressed(M)) and bone is None:                                                 # no skin comes through: what lay outside its own body lies outside this one
        shoe = W is not None and W[:, [BN.index('foot.L'), BN.index('foot.R')]].sum(1).mean() > .5
        if shoe and _dressed(M): P_ = _together(M, V, P_, BVHTree.FromPolygons([Vector(v) for v in BODY['V']], BODY['F']))
        if shoe:                                                                               # a shoe is one form: it grows as a whole around this foot, not toe by toe
            for e in ('.L', '.R'):
                j = np.nonzero(W[:, BN.index('foot' + e)] > .5)[0]; f = np.array(BODY['V'], float); f = f[(f[:, 2] < .75) & (f[:, 0] * (1 if e == '.L' else -1) > 0)]
                if len(j) < 8 or not len(f): continue
                a, b = P_[j][:, :2].min(0), P_[j][:, :2].max(0); c, d = f[:, :2].min(0) - .035, f[:, :2].max(0) + .035; lo, hi = np.minimum(a, c), np.maximum(b, d); k = W[j, BN.index('foot' + e)][:, None] * _ramp((1.1 - P_[j, 2]) / .5)[:, None]; g = lo + (P_[j][:, :2] - a) / np.maximum(b - a, 1e-6) * (hi - lo); P_[j, :2] += (g - P_[j][:, :2]) * k
            P_ = _tuck(P_, L, I, _closed(M, V, L, I), _dressed(M))
        tr = BVHTree.FromPolygons([Vector(v) for v in BODY['V']], BODY['F']); cov = BODY['cover']; F = np.array([f[0] for f in BODY['F']]); L_ = [np.zeros(len(P_))]; at = np.r_[0, np.cumsum(L.astype(int))]; a = I.astype(int); b = np.concatenate([np.roll(a[s:e], -1) for s, e in zip(at, at[1:])]); a, b = np.r_[a, b], np.r_[b, a]; cnt = np.bincount(a, minlength=len(P_)) + 1e-9
        if _dressed(M) and not shoe: P_ = _together(M, V, P_, tr)
        for _ in range(0 if _dressed(M) and not shoe else 4):
            h = [tr.find_nearest(x) for x in P_.tolist()]; q = np.array([x[0][:] for x in h]); nq = np.array([x[1][:] for x in h]); d = ((P_ - q) * nq).sum(1); need = np.clip(cov[F[[x[2] for x in h]]] + .012 - d, 0, .35) * (np.linalg.norm(P_ - q, axis=1) < .4); need = need * (0 if shoe else 1); s = need.copy()
            for _ in range(60 if shoe else 8): s = np.maximum(need, .5 * s + .5 * np.bincount(a, s[b], len(P_)) / cnt)
            P_ = P_ + nq * s[:, None]
        P_ = P_ if shoe or _dressed(M) else _above(M, V, P_, L, I, tr); _hide(P_, L, I, shoe, whole=not any('alpha' in str(M['materials'][i]) for i in p['mats'] if i is not None and i >= 0)) if _dressed(M) else None; _LAID.append((M, V, P_)); h = [tr.find_nearest(x) for x in P_.tolist()]; q = np.array([x[0][:] for x in h]); hit = np.array([x[2] for x in h]); near = np.unique(hit[np.linalg.norm(P_ - q, axis=1) < .25]); vs = np.unique([i for f in near for i in BODY['F'][f]]).astype(int); far = np.zeros(len(cov)); np.maximum.at(far, F[hit], np.minimum(np.linalg.norm(P_ - q, axis=1), .2)); BODY['cover'][vs] = np.maximum(BODY['cover'][vs], np.maximum(far[vs], .015) + .004)
    at = np.r_[0, np.cumsum(L.astype(int))]; o = _object(n, P_, [I[s:e] for s, e in zip(at, at[1:])], U, [_example_mat(M, i, _col(color) if color else None, f'{n} {j}') for j, i in enumerate(p['mats'])], 'Hair' if p['kind'] == 'hair' else 'Clothes', mi=mi, bone=bone or ('head' if p['kind'] == 'hair' or W is not None and W[:, BN.index('head')].mean() > .8 else 'auto'))
    if _LAID and _LAID[-1][2] is P_: OBJ[n]['laid'] = len(_LAID) - 1
    if bone is None and W is not None: OBJ[n]['wt'] = {b: W[:, i] for i, b in enumerate(BN) if W[:, i].any()}
    if p['kind'] == 'hair' and P_[:, 2].min() < LAND['neck'] - .3: OBJ[n]['hangs'] = 'back' if P_[P_[:, 2] < LAND['neck']][:, 1].mean() > 0 else 'front'
    if p['kind'] == 'hair' and REAL.get('on'): REAL['scalp'] = np.array(_col(color) if color else M['materials'][p['mats'][0]]['color']) * .5; HAIR.setdefault('h', _hues(color or _models.hexed(M['materials'][p['mats'][0]]['color'])))
def _piece_noted(model, part, *a, **k):
    M = _example_model(model); p = next((p for p in M['pieces'] if p['name'].lower() == str(part).strip().lower()), None); return (_noted('locks', piece) if p and p['kind'] == 'hair' else piece)(model, part, *a, **k)
API['piece'] = _piece_noted
