#!/usr/bin/env python3
"""
Generate assets/miyazaki-map-data.js from a GeoJSON FeatureCollection downloaded
from official administrative boundary data. Standard-library only.

Usage:
  python scripts/build_map_from_geojson.py path/to/miyazaki.geojson

Accepted feature properties:
  N03_004 / municipality / name / 市町村名
Optional prefecture property N03_001 / prefecture / 都道府県名.
"""
import json, math, sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "miyazaki-map-data.js"
PADDING = 18
WIDTH, HEIGHT = 700, 900

def get_name(props):
    for key in ("N03_004", "municipality", "name", "市町村名", "NAME_2", "N03_003"):
        value = props.get(key)
        if value and str(value).strip():
            return str(value).strip()
    return ""

def geometry_rings(geometry):
    typ, coords = geometry.get("type"), geometry.get("coordinates", [])
    if typ == "Polygon":
        return coords
    if typ == "MultiPolygon":
        for polygon in coords:
            for ring in polygon:
                yield ring
    return

def iter_rings(geometry):
    typ, coords = geometry.get("type"), geometry.get("coordinates", [])
    if typ == "Polygon":
        yield from coords
    elif typ == "MultiPolygon":
        for polygon in coords:
            yield from polygon

def main():
    if len(sys.argv) < 2:
        raise SystemExit("使い方: python scripts/build_map_from_geojson.py <宮崎県のGeoJSONファイル>")
    src = Path(sys.argv[1])
    data = json.loads(src.read_text(encoding="utf-8"))
    features = data.get("features", [])
    # Group the many polygon fragments/islands belonging to the same municipality.
    # This GeoJSON has thousands of features but only 26 municipalities.
    grouped = defaultdict(list)
    for f in features:
        props = f.get("properties", {})
        pref = str(props.get("N03_001", props.get("prefecture", props.get("都道府県名", ""))))
        name = get_name(props)
        if pref and "宮崎" not in pref:
            continue
        if not name or not name.endswith(("市", "町", "村")):
            continue
        geom = f.get("geometry", {})
        if geom.get("type") in ("Polygon", "MultiPolygon"):
            grouped[name].append(geom)
    if not grouped:
        raise SystemExit("市町村フィーチャーが見つかりません。GeoJSONの属性名を確認してください。")

    points = []
    for geometries in grouped.values():
        for geom in geometries:
            for ring in iter_rings(geom):
                points.extend((float(p[0]), float(p[1])) for p in ring if len(p) >= 2)
    if not points:
        raise SystemExit("GeoJSONに座標がありません。")
    minlon = min(p[0] for p in points); maxlon = max(p[0] for p in points)
    minlat = min(p[1] for p in points); maxlat = max(p[1] for p in points)
    # Correct longitude scale by cos(latitude) to avoid a horizontally stretched map.
    lat0 = (minlat + maxlat) / 2
    sx = math.cos(math.radians(lat0))
    projected = [((lon-minlon)*sx, maxlat-lat) for lon,lat in points]
    pxmin = min(x for x,y in projected); pxmax = max(x for x,y in projected)
    pymin = min(y for x,y in projected); pymax = max(y for x,y in projected)
    scale = min((WIDTH-2*PADDING)/(pxmax-pxmin), (HEIGHT-2*PADDING)/(pymax-pymin))
    draw_w = (pxmax-pxmin)*scale; draw_h = (pymax-pymin)*scale
    xoff = (WIDTH-draw_w)/2; yoff = (HEIGHT-draw_h)/2

    def project(lon, lat):
        x = xoff + ((lon-minlon)*sx-pxmin)*scale
        y = yoff + ((maxlat-lat)-pymin)*scale
        return x,y

    out_features = []
    for name, geometries in sorted(grouped.items()):
        path_parts = []
        all_xy = []
        for geom in geometries:
            for ring in iter_rings(geom):
                if len(ring) < 3: continue
                coords = [project(float(p[0]), float(p[1])) for p in ring]
                all_xy.extend(coords)
                path_parts.append("M " + " L ".join(f"{x:.2f},{y:.2f}" for x,y in coords) + " Z")
        if not path_parts: continue
        # One path and one label per municipality; separate islands stay clickable.
        cx = sum(x for x,y in all_xy)/len(all_xy)
        cy = sum(y for x,y in all_xy)/len(all_xy)
        out_features.append({"name":name, "d":" ".join(path_parts), "label":{"x":round(cx,2),"y":round(cy,2)}})
    payload = {"viewBox":f"0 0 {WIDTH} {HEIGHT}", "features":out_features}
    OUT.write_text("window.MIYAZAKI_MAP_DATA = " + json.dumps(payload, ensure_ascii=False, separators=(",",":")) + ";\n", encoding="utf-8")
    print(f"生成完了: {OUT}（{len(out_features)}市町村）")
    print("注意: GeoJSONが宮崎県のみのデータか、属性 N03_001 / N03_004 を確認してください。")

if __name__ == "__main__":
    main()
