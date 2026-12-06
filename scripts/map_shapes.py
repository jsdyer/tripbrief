"""Rebuild the optional, local map asset with Shapely 2.1.2 and Natural Earth 5.1.2."""
from pathlib import Path
import hashlib, json, sys
from collections import defaultdict
from shapely import coverage_simplify, get_parts, union_all, Point
from shapely.geometry import shape

ROOT=Path(__file__).resolve().parents[1]
HASHES=['b8d421aca6e9e08e8cdf09cc26af111cc3e0deba4fe915611d58ade71e8a4db0',
        'e91f0f9518b24355ceec6668f4df874d6f39db7d0bc9ec22d9b14429bfb6be01']

def source(path,digest):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError('Review the Natural Earth edition before changing its checksum')
    return json.loads(raw)['features']

def xy(lon,lat):
    return [round((180+lon)*3,2),round((90-lat)*3,2)]

def path(g):
    def ring(r):
        return 'M'+' '.join(f'{x:g},{y:g}' for x,y in map(lambda p:xy(*p),r.coords[:-1]))+'Z'
    return ''.join(ring(r) for p in get_parts(g) for r in [p.exterior,*p.interiors])

def build(units,disputes):
    pieces=defaultdict(list)
    for f in units:
        p=f['properties']
        code={'PAZ':'PT-20','SOL':'SO','CYN':'CY','GAZ':'IL','WEB':'IL'}.get(p['GU_A3'],p['ISO_A2_EH'])
        for poly in get_parts(shape(f['geometry'])):
            lon,lat=poly.representative_point().coords[0]
            dest=code
            if code=='ES' and -19<lon<-13 and 27<lat<30:dest='IC'
            if code=='BQ' and lat>15:dest='-' # Bonaire only
            pieces[dest].append(poly)
    shapes={code:union_all(polys) for code,polys in pieces.items()}
    # Match travel.gc.ca/destinations/ukraine, which includes Crimea.
    crimea=next(shape(f['geometry']) for f in disputes if f['properties']['NAME']=='Crimea')
    shapes['RU']=shapes['RU'].difference(crimea)
    shapes['UA']=shapes['UA'].union(crimea)
    shapes['GI']=Point(-5.35,36.14).buffer(.006) # Locator only at this scale
    result={}
    for code,g in zip(shapes,coverage_simplify(list(shapes.values()),.14)):
        biggest=max(get_parts(g),key=lambda p:p.area)
        pin=xy(*biggest.representative_point().coords[0])
        if code=='AQ':pin=xy(30,-80)
        bounds=biggest.bounds
        result[code]=dict(d=path(g),pin=pin,size=round(biggest.area*9,3),
                          span=round(max(bounds[2]-bounds[0],2*(bounds[3]-bounds[1]))*3,2))
    return result

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('Supply the map units and breakaway disputed areas GeoJSON files')
    shapes=build(*(source(p,d) for p,d in zip(sys.argv[1:],HASHES)))
    countries=json.loads((ROOT/'web/data/index.json').read_text())['countries']
    missing={c['code'] for c in countries}-shapes.keys()
    if missing:raise ValueError(f'Review unmatched destinations {missing}')
    (ROOT/'web/data/map.json').write_text(json.dumps(shapes,sort_keys=True,separators=(',',':'))+'\n')
