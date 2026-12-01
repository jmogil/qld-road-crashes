"""Build data files for the QLD crash map.
Inputs: crashes.jsonl (data.qld datastore), sa2.json / lga.json (ABS ASGS 2021 via geo.abs.gov.au),
erp_sa.csv / erp_lga.csv (ABS Data API).
Outputs: data/crashes.js (gzipped columnar typed arrays, base64), data/areas.js (attributes, ERP, contiguity)."""
import json, csv, gzip, base64, sys, collections
import numpy as np
from shapely.geometry import shape, Point
from shapely.strtree import STRtree
from shapely.ops import unary_union

CR, SA2F, LGAF, ERPSA, ERPLGA, OUT, REGF = sys.argv[1:8]
REGS = ["Brisbane","Central","Far Northern","North Coast","Northern","South Eastern","Southern"]
region_lines = open(REGF)

# ---------- areas ----------
def load(fp, code, name):
    out = []
    for f in json.load(open(fp))['features']:
        if not f.get('geometry'): continue
        g = shape(f['geometry'])
        if g.is_empty: continue
        if not g.is_valid: g = g.buffer(0)
        out.append((f['properties'], g))
    return out

sa2 = load(SA2F, 'sa2_code_2021', 'sa2_name_2021')
lga = load(LGAF, 'lga_code_2021', 'lga_name_2021')
print('sa2', len(sa2), 'lga', len(lga))

sa2_codes = [p['sa2_code_2021'] for p, _ in sa2]
sa3_codes = sorted({p['sa3_code_2021'] for p, _ in sa2})
sa4_codes = sorted({p['sa4_code_2021'] for p, _ in sa2})
lga_codes = [p['lga_code_2021'] for p, _ in lga]
sa3_name = {p['sa3_code_2021']: p['sa3_name_2021'] for p, _ in sa2}
sa4_name = {p['sa4_code_2021']: p['sa4_name_2021'] for p, _ in sa2}

def adjacency(geoms, tol=0.0015):
    """Queen-style contiguity on generalised polygons: shared boundary within ~150 m.
    Units with no contiguous neighbour (islands) get their nearest polygon."""
    tree = STRtree(geoms)
    nb = [set() for _ in geoms]
    for i, g in enumerate(geoms):
        gb = g.buffer(tol)
        for j in tree.query(gb, predicate='intersects'):
            j = int(j)
            if j != i: nb[i].add(j); nb[j].add(i)
    isl = 0
    for i, g in enumerate(geoms):
        if not nb[i]:
            isl += 1
            d = sorted((g.distance(h), j) for j, h in enumerate(geoms) if j != i)[0][1]
            nb[i].add(d); nb[d].add(i)
    print('islands linked to nearest:', isl)
    return [sorted(s) for s in nb]

sa2_geoms = [g for _, g in sa2]
lga_geoms = [g for _, g in lga]
adj_sa2 = adjacency(sa2_geoms)
adj_lga = adjacency(lga_geoms)
sa2_to_sa3 = [sa3_codes.index(p['sa3_code_2021']) for p, _ in sa2]
sa2_to_sa4 = [sa4_codes.index(p['sa4_code_2021']) for p, _ in sa2]
def agg_adj(mapping, n):
    nb = [set() for _ in range(n)]
    for i, ns in enumerate(adj_sa2):
        for j in ns:
            a, b = mapping[i], mapping[j]
            if a != b: nb[a].add(b); nb[b].add(a)
    return [sorted(s) for s in nb]
adj_sa3 = agg_adj(sa2_to_sa3, len(sa3_codes))
adj_sa4 = agg_adj(sa2_to_sa4, len(sa4_codes))

# area (sq km)
area_sa2 = [p['area_albers_sqkm'] for p, _ in sa2]
area_sa3 = [0.0] * len(sa3_codes); area_sa4 = [0.0] * len(sa4_codes)
for i, a in enumerate(area_sa2):
    area_sa3[sa2_to_sa3[i]] += a; area_sa4[sa2_to_sa4[i]] += a
area_lga = [p['area_albers_sqkm'] for p, _ in lga]

# ---------- ERP ----------
YEARS = list(range(2001, 2026))
erp = collections.defaultdict(dict)
for r in csv.DictReader(open(ERPSA)):
    erp[(r['REGION_TYPE'], r['ASGS_2021'])][int(r['TIME_PERIOD'])] = int(float(r['OBS_VALUE']))
for r in csv.DictReader(open(ERPLGA)):
    if r['REGION_TYPE'] == 'LGA2025':
        erp[('LGA', r['REGION'])][int(r['TIME_PERIOD'])] = int(float(r['OBS_VALUE']))
def erp_series(rt, codes):
    out = []; miss = 0
    for c in codes:
        s = erp.get((rt, c))
        if not s: miss += 1; out.append([None] * len(YEARS)); continue
        out.append([s.get(y) for y in YEARS])
    print(rt, 'ERP missing', miss)
    return out

# ---------- crashes ----------
F = ["ref","sev","year","month","dow","hour","nature","ctype","lon","lat","street","suburb","auth","speed","light","surface","dca","fat","hosp","med","minor","tot","moto","truck","bike","ped","bus"]
MONTHS = ["January","February","March","April","May","June","July","August","September","October","November","December"]
DOWS = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
SEV = ["Fatal","Hospitalisation","Medical treatment","Minor injury","Property damage only"]
dicts = {k: {} for k in ["nature","ctype","auth","speed","light","surface","dca","street","suburb"]}
def code(k, v):
    v = v if v not in (None, "") else "Unknown"
    d = dicts[k]
    if v not in d: d[v] = len(d)
    return d[v]
def ival(v):
    try: return int(float(v))
    except: return 0

sa2_tree = STRtree(sa2_geoms); lga_tree = STRtree(lga_geoms)
def locate(tree, geoms, pt):
    hits = tree.query(pt, predicate='within')
    if len(hits): return int(hits[0])
    j = tree.query_nearest(pt, max_distance=0.01)  # ~1 km tolerance for coastline/generalisation
    return int(j[0]) if len(j) else -1

rows = []; nogeo = 0; unloc = 0
sa2_reg = [collections.Counter() for _ in sa2]
for line in open(CR):
    r = dict(zip(F, json.loads(line)))
    rg = json.loads(next(region_lines)); assert rg[0] == r['ref']
    preg = REGS.index(rg[1]) if rg[1] in REGS else 255
    try:
        lon, lat = float(r['lon']), float(r['lat'])
    except (TypeError, ValueError):
        nogeo += 1; continue
    if not (137 < lon < 154.5 and -29.5 < lat < -9): nogeo += 1; continue
    pt = Point(lon, lat)
    s2 = locate(sa2_tree, sa2_geoms, pt); lg = locate(lga_tree, lga_geoms, pt)
    if s2 < 0: unloc += 1
    elif preg != 255: sa2_reg[s2][preg] += 1
    units = (ival(r['moto']) > 0) | (ival(r['truck']) > 0) << 1 | (ival(r['bike']) > 0) << 2 | (ival(r['ped']) > 0) << 3 | (ival(r['bus']) > 0) << 4
    h = r['hour']
    rows.append((
        round(lon * 1e5), round(lat * 1e5), int(r['year']) - 2000,
        MONTHS.index(r['month']) + 1 if r['month'] in MONTHS else 0,
        DOWS.index(r['dow']) if r['dow'] in DOWS else 7,
        int(h) if h not in (None, "") else 255,
        SEV.index(r['sev']),
        code('nature', r['nature']), code('ctype', r['ctype']), code('speed', r['speed']),
        code('light', r['light']), code('surface', r['surface']), code('auth', r['auth']), code('dca', r['dca']),
        units, min(ival(r['fat']), 255), min(ival(r['hosp']), 255), min(ival(r['med']), 255), min(ival(r['minor']), 255),
        s2 if s2 >= 0 else 65535, lg if lg >= 0 else 255,
        code('street', r['street']), code('suburb', r['suburb']), int(r['ref']), preg))
print('rows', len(rows), 'no/invalid coords', nogeo, 'outside SA2 (>1km)', unloc)

cols = [("lon","i4"),("lat","i4"),("year","u1"),("month","u1"),("dow","u1"),("hour","u1"),("sev","u1"),
        ("nature","u1"),("ctype","u1"),("speed","u1"),("light","u1"),("surface","u1"),("auth","u1"),("dca","u1"),
        ("units","u1"),("fat","u1"),("hosp","u1"),("med","u1"),("minor","u1"),
        ("sa2","u2"),("lga","u1"),("street","u4" if len(dicts['street']) > 65535 else "u2"),("suburb","u2"),("ref","u4"),("preg","u1")]
for k in dicts: assert len(dicts[k]) < (256 if k not in ('street','suburb') else 1 << 32), k
arr = list(zip(*rows))
buf = bytearray(); meta_cols = []
for (name, dt), vals in zip(cols, arr):
    a = np.asarray(vals, dtype='<' + dt)
    while len(buf) % 4: buf.append(0)  # alignment for typed-array views
    meta_cols.append({"name": name, "type": dt, "offset": len(buf)})
    buf += a.tobytes()
gz = gzip.compress(bytes(buf), 9)
print('raw MB', len(buf) / 1e6, 'gz MB', len(gz) / 1e6)
inv = lambda d: [k for k, _ in sorted(d.items(), key=lambda kv: kv[1])]
meta = {"n": len(rows), "cols": meta_cols, "years": [2001, 2025], "sev": SEV,
        "dict": {k: inv(v) for k, v in dicts.items()}, "nogeo": nogeo, "unloc": unloc}
with open(OUT + '/crashes.js', 'w') as f:
    f.write('window.CRASH_META=' + json.dumps(meta, separators=(',', ':')) + ';\n')
    f.write('window.CRASH_GZ="' + base64.b64encode(gz).decode() + '";\n')

# SA2 -> police region by modal recorded region; SA2s without crashes take neighbours' modal region
sa2_to_reg = [c.most_common(1)[0][0] if c else -1 for c in sa2_reg]
purity = [c.most_common(1)[0][1] / sum(c.values()) for c in sa2_reg if c]
print('SA2 region purity: mean %.4f, min %.3f, n<0.9: %d' % (sum(purity)/len(purity), min(purity), sum(p < 0.9 for p in purity)))
for _ in range(10):
    for i, v in enumerate(sa2_to_reg):
        if v < 0:
            cc = collections.Counter(sa2_to_reg[j] for j in adj_sa2[i] if sa2_to_reg[j] >= 0)
            if cc: sa2_to_reg[i] = cc.most_common(1)[0][0]
assert min(sa2_to_reg) >= 0
# share of crashes whose recorded region matches their SA2's assigned region
tot = sum(sum(c.values()) for c in sa2_reg); hit = sum(c[sa2_to_reg[i]] for i, c in enumerate(sa2_reg))
print('crashes inside matching derived region: %.4f' % (hit / tot))
erp_sa2 = erp_series('SA2', sa2_codes)
erp_reg = [[0] * len(YEARS) for _ in REGS]
for i, ser in enumerate(erp_sa2):
    for y, v in enumerate(ser): erp_reg[sa2_to_reg[i]][y] += v or 0
area_reg = [0.0] * len(REGS)
for i, a in enumerate(area_sa2): area_reg[sa2_to_reg[i]] += a
adj_reg = agg_adj(sa2_to_reg, len(REGS))
areas = {
    "years": YEARS,
    "sa2": {"code": sa2_codes, "name": [p['sa2_name_2021'] for p, _ in sa2], "sqkm": area_sa2,
            "erp": erp_series('SA2', sa2_codes), "adj": adj_sa2, "sa3": sa2_to_sa3, "sa4": sa2_to_sa4, "preg": sa2_to_reg},
    "sa3": {"code": sa3_codes, "name": [sa3_name[c] for c in sa3_codes], "sqkm": area_sa3,
            "erp": erp_series('SA3', sa3_codes), "adj": adj_sa3},
    "sa4": {"code": sa4_codes, "name": [sa4_name[c] for c in sa4_codes], "sqkm": area_sa4,
            "erp": erp_series('SA4', sa4_codes), "adj": adj_sa4},
    "preg": {"code": REGS, "name": [r + " (QPS region)" for r in REGS], "sqkm": area_reg, "erp": erp_reg, "adj": adj_reg,
             "match": round(hit / tot, 4)},
    "lga": {"code": lga_codes, "name": [p['lga_name_2021'] for p, _ in lga], "sqkm": area_lga,
            "erp": erp_series('LGA', lga_codes), "adj": adj_lga},
}
with open(OUT + '/areas.js', 'w') as f:
    f.write('window.AREAS=' + json.dumps(areas, separators=(',', ':')) + ';\n')

# write cleaned boundary GeoJSON (index order) for mapshaper simplification
def fc(items, props):
    return {"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": props(i, p), "geometry": g.__geo_interface__} for i, (p, g) in enumerate(items)]}
json.dump(fc(sa2, lambda i, p: {"i": i, "sa3": sa2_to_sa3[i], "sa4": sa2_to_sa4[i], "preg": sa2_to_reg[i]}), open(OUT + '/../build_sa2.json', 'w'))
json.dump(fc(lga, lambda i, p: {"i": i}), open(OUT + '/../build_lga.json', 'w'))
print('done')
