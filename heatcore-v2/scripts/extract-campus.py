#!/usr/bin/env python3
"""Clip an OSM PBF to Tongji Jiading, preserving open-data provenance.

pip install osmium
python scripts/extract-campus.py path/to/shanghai.osm.pbf
"""

import collections
import datetime
import json
import pathlib
import sys

import osmium

ROOT = pathlib.Path(__file__).resolve().parents[1]
BBOX = (121.2000, 31.2788, 121.2190, 31.2942)
factory = osmium.geom.GeoJSONFactory()


def inside(point):
    x, y = point[:2]
    return BBOX[0] <= x <= BBOX[2] and BBOX[1] <= y <= BBOX[3]


def numeric(value):
    if not value:
        return None
    try:
        return float(value.split(';')[0].replace('m', '').strip())
    except ValueError:
        return None


def height(tags):
    explicit = numeric(tags.get('height'))
    if explicit:
        return explicit, False, 'height'
    levels = numeric(tags.get('building:levels'))
    if levels:
        return levels * 3.3, True, 'levels × 3.3 m'
    typ = tags.get('building', '')
    guess = {'dormitory': 21, 'apartments': 21, 'residential': 18,
             'university': 18, 'school': 18, 'industrial': 12,
             'warehouse': 10, 'sports_hall': 16, 'sports_centre': 16,
             'roof': 4, 'shed': 4, 'garage': 4}.get(typ, 15)
    return guess, True, 'typology assumption'


class Campus(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.features = []
        self.seen = set()
        self.landmarks = []

    def add(self, ident, kind, geom, tags):
        if (ident, kind) in self.seen:
            return
        self.seen.add((ident, kind))
        props = {'kind': kind, 'osm_id': str(ident), 'source': 'OpenStreetMap'}
        for key in ('name', 'name:en', 'building', 'highway', 'waterway', 'sport', 'leisure'):
            if key in tags:
                props[key] = tags[key]
        if kind == 'building':
            props['height'], props['estimated'], props['height_source'] = height(tags)
            if tags.get('building:levels'):
                props['levels'] = numeric(tags['building:levels'])
        if kind == 'road':
            widths = {'footway': 2.5, 'path': 2, 'steps': 2, 'cycleway': 2.5,
                      'service': 5, 'residential': 7, 'unclassified': 8,
                      'tertiary': 12, 'secondary': 16, 'primary': 20}
            props['width'] = numeric(tags.get('width')) or widths.get(tags.get('highway'), 5)
        self.features.append({'type': 'Feature', 'id': str(ident), 'properties': props, 'geometry': geom})

    def node(self, node):
        if node.location.valid() and inside((node.location.lon, node.location.lat)):
            tags = dict(node.tags)
            if tags.get('name') and any(k in tags for k in ('amenity', 'shop', 'tourism', 'leisure')):
                self.landmarks.append({'name': tags['name'], 'lon': node.location.lon, 'lat': node.location.lat,
                                       'amenity': tags.get('amenity', ''), 'osm_id': str(node.id)})

    def way(self, way):
        tags = dict(way.tags)
        kind = None
        if tags.get('highway') and not tags.get('area') == 'yes':
            kind = 'road'
        elif tags.get('waterway'):
            kind = 'waterway'
        if not kind:
            return
        try:
            geom = json.loads(factory.create_linestring(way))
        except Exception:
            return
        pts = geom['coordinates']
        if any(inside(p) for p in pts):
            # Retain only in-bounds chains. Segment endpoints are close to the
            # crop, preserving actual OSM locations without invented geometry.
            runs, run = [], []
            for p in pts:
                if inside(p):
                    run.append(p)
                else:
                    if len(run) > 1:
                        runs.append(run)
                    run = []
            if len(run) > 1:
                runs.append(run)
            for i, chain in enumerate(runs):
                self.add(f'way/{way.id}/{i}', kind,
                         {'type': 'LineString', 'coordinates': chain}, tags)

    def area(self, area):
        tags = dict(area.tags)
        kind = None
        if tags.get('building') or tags.get('building:part'):
            kind = 'building'
        elif tags.get('natural') == 'water' or tags.get('water') or tags.get('waterway') == 'riverbank':
            kind = 'water'
        elif tags.get('amenity') == 'university' and area.orig_id() == 384531657:
            kind = 'campus'
        elif tags.get('leisure') in ('pitch', 'track'):
            kind = 'sport'
        if not kind:
            return
        try:
            geom = json.loads(factory.create_multipolygon(area))
        except Exception:
            return
        for index, polygon in enumerate(geom['coordinates']):
            if any(inside(p) for ring in polygon for p in ring):
                typ = 'way' if area.from_way() else 'relation'
                self.add(f'{typ}/{area.orig_id()}/{index}', kind,
                         {'type': 'Polygon', 'coordinates': polygon}, tags)


def main():
    handler = Campus()
    handler.apply_file(sys.argv[1], locations=True)
    features = handler.features
    counts = collections.Counter(f['properties']['kind'] for f in features)
    buildings = [f for f in features if f['properties']['kind'] == 'building']
    explicit = sum(not f['properties']['estimated'] for f in buildings)
    output = ROOT / 'public/data'
    output.mkdir(parents=True, exist_ok=True)
    meta = {
        'title': '同济大学嘉定校区开放空间数据', 'bbox': BBOX,
        'downloadedAt': datetime.date.today().isoformat(),
        'osmSnapshot': '2026-11-17T21:24:30Z',
        'source': 'OpenStreetMap via Geofabrik Shanghai',
        'sourceUrl': 'https://download.geofabrik.de/asia/china/shanghai.html',
        'sourceFileUrl': 'https://download.geofabrik.de/asia/china/shanghai-261117.osm.pbf',
        'sourceFileMd5': 'd6636be7af0d0c44feaf6f961564727f',
        'license': 'ODbL-1.0', 'licenseUrl': 'https://www.openstreetmap.org/copyright',
        'attribution': '© OpenStreetMap contributors',
        'counts': dict(counts),
        'heightCoverage': {'total': len(buildings), 'explicitMetres': explicit,
                           'estimated': len(buildings) - explicit},
        'notes': [
            '建筑、道路、水系轮廓来自真实 OSM 数据；未添加虚构建筑。',
            '高度优先使用 OSM height；缺失时以楼层 × 3.3 m 或建筑类型假设，estimated 字段逐栋标注。',
            '模型是校园尺度示意白模，非测绘/BIM模型。',
            '未使用 Google、百度、高德材质、建筑或管网数据。',
            '能源模块、热汇节点和连接线路属于方案设计，不属于现状设施。',
        ],
        'landmarks': handler.landmarks,
    }
    collection = {'type': 'FeatureCollection', 'name': 'Tongji Jiading Campus',
                  'bbox': BBOX, 'metadata': meta, 'features': features}
    (output / 'campus.geojson').write_text(json.dumps(collection, ensure_ascii=False, separators=(',', ':')))
    (output / 'sources.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2))
    print(json.dumps(meta, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
