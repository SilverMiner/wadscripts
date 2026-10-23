#!/usr/bin/env python2

#13:11 07.03.2025 SilverMiner rexlat
#19:07 05.10.2026 SilverMiner TORCHES TO AMBIENTS
#23:25 08.10.2026 SilverMiner WATER TO AMBIENTS
PATIENT = ["MAP01.WAD"]
DEBUG = False
OVERRIDEAMBS = True
#FALSE FOR 18:13 16.10.2026
#21:41 08.10.2026
FORCE_ONLY_WAGGLING = True

#23:25 08.10.2026
#TODO: objedinit funkzional rasstavlenija embijentov dlae:
#FAKELOV VODOPADOV POTOKOV PORTALOV MARBFEJSOV LAMP
#TICHAJA VODICZKA JEST V QUAKE 2

#21:05 12.10.2026
GORELKI = [44, 45, 46, 55, 56, 57, 70]
#20:47 17.10.2026
LAMPY = [2028, 86, 85]

from sys import argv
from omg import *
from omg.mapedit import *
import math
import random
from collections import defaultdict

### --- Настройки ---
##R = 512              # радиус затухания (звук = 0 на этом расстоянии)
###R_EFF = 448           # рабочий радиус (запас, чтобы факел был реально слышен)
##R_EFF = R - 64
##R2 = R_EFF * R_EFF
##MERGE_DIST2 = R_EFF * R_EFF
# --- Настройки ---
R_DEFAULT = 512              # радиус затухания по умолчанию
R_EFF_DEFAULT = R_DEFAULT - 64

SHOW_LINKS = True
SHOW_RADIUS = True
SHOW_GRID = True

random.seed(42)

FLAT_PATTERNS = [
    "FWATER",
    "SWATER",
    "NUKAGE",
    "BLOOD",
    "LAVA",
    "SLIME",  
]
WFALL_PATTERNS = [
    "FALL"
    ]
PORTAL_PATTERNS = [
    "TWIST"
    ]
TRIPPY_PATTERNS = [
    "FIREMAG"
    ]
CREEPY_PATTERNS = [
    "MARBFAC"
    ]
LITE_PATTERNS = [
    "LITE"
    ]
def get_tex(tx):
    if isinstance(tx, bytes):
        return tx.split(b'\x00', 1)[0].decode('ascii', 'ignore').strip().upper()
    return tx.split('\x00', 1)[0].strip().upper()

def is_wfall(name):
    if not name:
        return False
    f = name.upper()
    return any(p in name for p in WFALL_PATTERNS)

def is_portal(name):
    if not name:
        return False
    f = name.upper()
    return any(p in name for p in PORTAL_PATTERNS)

def is_trippy(name):
    if not name:
        return False
    f = name.upper()
    return any(p in name for p in TRIPPY_PATTERNS)

def is_creepy(name):
    if not name:
        return False
    f = name.upper()
    return any(p in name for p in CREEPY_PATTERNS)

def is_liquid(flat_name):
    """True, если flat похож на жидкость по паттерну."""
    if not flat_name:
        return False
    f = flat_name.upper()
    return any(f.startswith(p) for p in FLAT_PATTERNS)
#20:40 17.10.2026
def is_lite(flat_name):
    if not flat_name:
        return False
    f = flat_name.upper()
    return any(f.startswith(p) for p in LITE_PATTERNS)

def subsector_centers(mapa):
    ed = MapEditor(mapa)
    result = []

    #21:21 09.10.2026
    #prepare 252 and 253 set
    potok_set = set()

    for li, linedef in enumerate(ed.linedefs):
        if linedef.action == 253:
            potok_set.add(linedef.tag)
    
    if not ed.ssectors or not ed.segs:
        print("  !! ed.ssectors=%d ed.segs=%d — нод нет или они не распарсились"
              % (len(ed.ssectors), len(ed.segs)))
        return result

    n_ssec = len(ed.ssectors)
    n_seg  = len(ed.segs)
    n_line = len(ed.linedefs)
    n_side = len(ed.sidedefs)
    n_sec  = len(ed.sectors)
    n_vert = len(ed.vertexes)

    for si, ss in enumerate(ed.ssectors):
        seg_a = ss.seg_a
        seg_b = ss.seg_a + ss.numsegs
        if seg_a < 0 or seg_b > n_seg:
            if DEBUG:
                print("  ssec %d: seg range %d..%d вне SEGS (%d)"
                      % (si, seg_a, seg_b, n_seg))
            continue

        verts = set()
        sectors = set()
        bad = []
        for seg_idx in range(seg_a, seg_b):
            seg = ed.segs[seg_idx]
            verts.add(seg.vx_a)
            verts.add(seg.vx_b)

            if not (0 <= seg.line < n_line):
                bad.append((seg_idx, 'line OOB %d' % seg.line))
                continue
            ld = ed.linedefs[seg.line]

            # seg.side: 0 = front, 1 = back  (не индекс sidedef!)
            if seg.side == 0:
                sd_idx = ld.front
            elif seg.side == 1:
                sd_idx = ld.back
            else:
                bad.append((seg_idx, 'side not 0/1: %d' % seg.side))
                continue

            if sd_idx == Linedef.NONE or not (0 <= sd_idx < n_side):
                bad.append((seg_idx, 'sidedef NONE/OOB %d' % sd_idx))
                continue

            sec_i = ed.sidedefs[sd_idx].sector
            if 0 <= sec_i < n_sec:
                sectors.add(sec_i)
            else:
                bad.append((seg_idx, 'sector OOB %d' % sec_i))

        if DEBUG and bad:
            print("  ssec %d: плохие seg'и: %s" % (si, bad))

        verts = {v for v in verts if 0 <= v < n_vert}
        if not verts:
            if DEBUG:
                print("  ssec %d: нет валидных вершин" % si)
            continue
        if not sectors:
            if DEBUG:
                print("  ssec %d: нет валидного сектора" % si)
            continue
        if DEBUG and len(sectors) > 1:
            print("  ssec %d: сегменты ссылаются на разные сектора: %s"
                  % (si, sectors))

        for sector_idx in sectors:
            floor = get_tex(ed.sectors[sector_idx].tx_floor)
            tag = ed.sectors[sector_idx].tag
            if DEBUG:
                print("  ssec %d sec %d floor=%r match=%s"
                      % (si, sector_idx, floor, is_liquid(floor)))
                
            #21:15 09.10.2026
            #ogurtsy seem to give kiszecznaja paloczka to ma family
            #floor is liquid now.
            #i can check it for being either stream or waggling floor
            #first i check if it is within magic range 181-200
            #then i check if there is a 252 or 253 scroller pointing at it
            
            if not is_liquid(floor):
                continue

            tag = ed.sectors[sector_idx].tag   # если ещё не вынесено

            is_waggle = (181 <= tag <= 200) or not FORCE_ONLY_WAGGLING
            
            if not is_waggle and tag not in potok_set:
                continue

            xs = [ed.vertexes[v].x for v in verts]
            ys = [ed.vertexes[v].y for v in verts]
            cx = int(round(sum(xs) / float(len(xs))))
            cy = int(round(sum(ys) / float(len(ys))))
            result.append((si, sector_idx, floor, (cx, cy)))

    return result

def d2(a, b):
    dx = a[0] - b[0]
    dy = a[1] - b[1]
    return dx * dx + dy * dy
#20:10 09.10.2026
def d2v(v1, v2):
    dx = v1.x - v2.x
    dy = v1.y - v2.y
    return dx*dx + dy*dy

# ---------- Минимальный охватывающий круг (Welzl) ----------
def _circle_from2(a, b):
    cx = (a[0] + b[0]) / 2
    cy = (a[1] + b[1]) / 2
    r2 = ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) / 4
    return cx, cy, r2


def _circle_from3(a, b, c):
    ax, ay = a
    bx, by = b
    cx_, cy_ = c
    d = 2 * (ax * (by - cy_) + bx * (cy_ - ay) + cx_ * (ay - by))
    if abs(d) < 1e-9:
        best = None
        for p, q in [(a, b), (b, c), (a, c)]:
            cc = _circle_from2(p, q)
            if best is None or cc[2] > best[2]:
                best = cc
        return best
    ux = ((ax * ax + ay * ay) * (by - cy_)
          + (bx * bx + by * by) * (cy_ - ay)
          + (cx_ * cx_ + cy_ * cy_) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx_ - bx)
          + (bx * bx + by * by) * (ax - cx_)
          + (cx_ * cx_ + cy_ * cy_) * (bx - ax)) / d
    r2 = (ax - ux) ** 2 + (ay - uy) ** 2
    return ux, uy, r2


def mec(points):
    """Минимальный охватывающий круг. Возвращает (cx, cy, r2)."""
    pts = list(points)
    if not pts:
        return 0.0, 0.0, 0.0
    random.shuffle(pts)

    def in_circle(p, c):
        return (p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2 <= c[2] + 1e-9

    def welzl(P, Rset):
        if not P or len(Rset) == 3:
            if len(Rset) == 0:
                return 0.0, 0.0, 0.0
            if len(Rset) == 1:
                return float(Rset[0][0]), float(Rset[0][1]), 0.0
            if len(Rset) == 2:
                return _circle_from2(Rset[0], Rset[1])
            return _circle_from3(*Rset)
        p = P[-1]
        rest = P[:-1]
        c = welzl(rest, Rset)
        if in_circle(p, c):
            return c
        return welzl(rest, Rset + [p])

    return welzl(pts, [])


# ---------- Union-Find ----------
class DSU:
    def __init__(self, n):
        self.p = list(range(n))

    def find(self, x):
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[rb] = ra


def cluster(points, r_eff):
    n = len(points)
    dsu = DSU(n)
    limit = (2 * r_eff) ** 2
    for i in range(n):
        xi, yi = points[i]
        for j in range(i + 1, n):
            dx = xi - points[j][0]
            dy = yi - points[j][1]
            if dx * dx + dy * dy < limit:
                dsu.union(i, j)
    groups = defaultdict(list)
    for i in range(n):
        groups[dsu.find(i)].append(points[i])
    return list(groups.values())


# ---------- Кандидаты на позицию источника ----------
def centroid(points):
    cx = round(sum(p[0] for p in points) / len(points))
    cy = round(sum(p[1] for p in points) / len(points))
    return (cx, cy)


def candidates_for(f, pool, r_eff, r2):
    neigh = [p for p in pool if d2(f, p) < (2 * r_eff) ** 2]
    if not neigh:
        return [f]

    cands = [f, centroid(neigh)]

    # MEC по всей окрестности
    cx, cy, _ = mec(neigh)
    p1 = (round(cx), round(cy))
    if p1 not in cands:
        cands.append(p1)

    # MEC по компактному ядру в радиусе r_eff
    core = [p for p in neigh if d2(f, p) < r2]
    if len(core) >= 2:
        cx, cy, _ = mec(core)
        p2 = (round(cx), round(cy))
        if p2 not in cands:
            cands.append(p2)

    return cands


# ---------- Покрытие одного кластера ----------
def cover_cluster(cluster_pts, r_eff, r2):
    remaining = list(cluster_pts)
    sources = []
    while remaining:
        best_pos = None
        best_cover = []
        best_score = -1
        for f in remaining:
            for c in candidates_for(f, remaining, r_eff, r2):
                cover = [p for p in remaining if d2(c, p) < r2]
                if cover:
                    max_d2 = max(d2(c, p) for p in cover)
                    score = len(cover) * 10_000_000 - max_d2
                    if score > best_score:
                        best_score = score
                        best_pos = c
                        best_cover = cover
        if best_pos is None or not best_cover:
            best_pos = remaining[0]
            best_cover = [remaining[0]]
        sources.append(best_pos)
        covered = set(best_cover)
        remaining = [p for p in remaining if p not in covered]
    return sources


# ---------- Слияние близких источников ----------
def merge_sources(sources, all_torches, r2, merge_dist2):
    changed = True
    while changed:
        changed = False
        n = len(sources)
        for i in range(n):
            for j in range(i + 1, n):
                if d2(sources[i], sources[j]) >= merge_dist2:
                    continue
                covered_i = [p for p in all_torches if d2(sources[i], p) < r2]
                covered_j = [p for p in all_torches if d2(sources[j], p) < r2]
                union_pts = list(set(covered_i) | set(covered_j))
                if not union_pts:
                    continue
                cx, cy, r2mec = mec(union_pts)
                if r2mec >= r2:
                    continue
                merged = (round(cx), round(cy))
                if all(d2(merged, p) < r2 for p in union_pts):
                    sources = [s for k, s in enumerate(sources)
                               if k != i and k != j]
                    sources.append(merged)
                    changed = True
                    break
            if changed:
                break
    return sources


# ---------- Основная функция ----------
def lessen_sources(torches, r=None):
    if r is None:
        r = R_DEFAULT
    r_eff = r - 64
    r2 = r_eff * r_eff
    merge_dist2 = r_eff * r_eff

    clusters = cluster(torches, r_eff)
    sources = []
    for cl in clusters:
        sources.extend(cover_cluster(cl, r_eff, r2))
    sources = merge_sources(sources, torches, r2, merge_dist2)
    return sources

#21:58 15.10.2026
#objedinil 2 funkzii.
def get_textured_lines(mapa, matcher, thres = 39):
    ed = MapEditor(mapa)
    result = []
    for idx, line in enumerate(ed.linedefs):
        side_indices = []
        if line.front != 0xFFFF:
            side_indices.append(line.front)
        if line.back != 0xFFFF:
            side_indices.append(line.back)

        found = False
        for si in side_indices:
            side = ed.sidedefs[si]
            tx_up, tx_mid, tx_low = (
                v for v in (side.tx_up, side.tx_mid, side.tx_low)
            )
            if any(matcher(p) for p in (tx_up, tx_mid, tx_low)):
                found = True
                break

        if found:
            v1 = ed.vertexes[line.vx_a]
            v2 = ed.vertexes[line.vx_b]
            if d2v(v1, v2) > thres**2:
                result.extend(((v1.x, v1.y), (v2.x, v2.y)))
    return result

def putambs(mapa, mapname, ambienty, AMBIENT_TYPE = 14031):
    
    ed = MapEditor(mapa)

    # Сначала проверяем, нет ли уже амбиентов — одним проходом
    if not OVERRIDEAMBS and any(t.type == AMBIENT_TYPE for t in ed.things):
        print('%s already has %d type ambs' % (mapname, AMBIENT_TYPE))
        return ed.to_lumps(), False
    if OVERRIDEAMBS:
        ed.things = [t for t in ed.things if t.type != AMBIENT_TYPE]

    for amb in ambienty:
        new_thing = Thing()
        new_thing.x, new_thing.y = amb
        new_thing.angle = 0
        new_thing.type = AMBIENT_TYPE
        new_thing.flags = 7
        ed.things.append(new_thing)
        
    print('placed %d %d ambov' % (len(ambienty), AMBIENT_TYPE))
    return ed.to_lumps(), True

def findgroup(mapa, mapname, ednumlist):
    ed = MapEditor(mapa)
    thingposes = []
    #21:08 12.10.2026
    #Collecting positions of things
    for thing in ed.things:
        if thing.type in ednumlist:
            thingposes.append((thing.x, thing.y))
    return thingposes

#22:02 15.10.2026
def apply_ambients(mapa, name, coords, amb_type, label):
    """Кладёт амбиенты типа amb_type; если нечего класть и OVERRIDEAMBS —
    вычищает старые. Возвращает (lumps, did_anything)."""
    if coords:
        lumps, changed = putambs(mapa, name, coords, amb_type)
        return lumps, changed
    if OVERRIDEAMBS:
        print('zeroed %s ambients' % label)
        ed = MapEditor(mapa)
        ed.things = [t for t in ed.things if t.type != amb_type]
        return ed.to_lumps(), True
    return mapa, False

def main(args):
    if len(args) < 2:
        print("    Omgifol script: change linedef specials\n")
        print("    Usage:")
        print("    actionsRemap.py input.wad output.wad [pattern]\n")
        print("    Relight all maps or those whose name match the given pattern")
        print("    (eg E?M4 or MAP*).")
        args += PATIENT * 2
        pass
    print("Loading %s..." % args[0])
    inwad = WAD()
    outwad = WAD()
    inwad.from_file(args[0])
    pattern = args[2] if len(args) == 3 else "*"
    did_anything = False
    for name in inwad.maps.find(pattern):
        print("Map %s" % name)
        mapa = inwad.maps[name]
    #18:17 09.10.2026
    #POISK WAGLAESZCZEJSAE VODICZKI 14031
        centers = subsector_centers(mapa)
        
        cum14031 = []
        subseccoords = [c for (_, _, _, c) in centers]
        wfallcoords = get_textured_lines(mapa, is_wfall)
        c1 = lessen_sources(subseccoords, r=511)
        c2 = lessen_sources(wfallcoords,  r=320)
        
        cum14031a = (
            c1
            + c2
        )
        cum14031 = lessen_sources(cum14031a, r=200)
        #print(cum14031[:6])


        mapa, ch = apply_ambients(mapa, name, cum14031, 14031, '14031'); did_anything |= ch
    #18:17 09.10.2026
    #POISK FAKELOV I GORAESZCZICH BOCZEK 14058
            
        fakela = findgroup(mapa, name, GORELKI)
        cum14058 = lessen_sources(fakela)
        mapa, ch = apply_ambients(mapa, name, cum14058, 14058, 'TORCH'); did_anything |= ch       
        
        #lumps, changed = put14058(mapa, name)
            
        
        #did_anything |= changed

    #23:26 09.10.2026
    #ONTO PORTALS AND HUMMING LAMPS
    #22:08 13.10.2026
        portalcoords = get_textured_lines(mapa, is_portal)
        cum14059 = lessen_sources(portalcoords, r=511)
        mapa, ch = apply_ambients(mapa, name, cum14059, 14059, 'PORTAL'); did_anything |= ch       
    #18:11 16.10.2026
    #FIREBLU and MARBFACES
        trippycoords = get_textured_lines(mapa, is_trippy)
        cum14060 = lessen_sources(trippycoords, r=511)
        mapa, ch = apply_ambients(mapa, name, cum14060, 14060, 'FIREBLUES'); did_anything |= ch

        creepycoords = get_textured_lines(mapa, is_creepy)
        cum14061 = lessen_sources(creepycoords, r=511)
        mapa, ch = apply_ambients(mapa, name, cum14061, 14061, 'MARBFACES'); did_anything |= ch

        lampy = findgroup(mapa, name, LAMPY)
        litecoords = get_textured_lines(mapa, is_lite, 31) + lampy
        cum14062 = lessen_sources(litecoords, r=250)
        mapa, ch = apply_ambients(mapa, name, cum14062, 14062, 'LIGHTS'); did_anything |= ch
        
        


#22:19 13.10.2026
#of course keep this line down here.
        #mapa = lumps
    #did_anything = False    #DEBUG
    if did_anything:
        outwad.maps[name] = mapa
        print("Saving %s..." % args[1])
        outwad.to_file(args[1])
    else:
        print("Did nothing for %s..." % args[1])   


if __name__ == "__main__":
    main(argv[1:])
