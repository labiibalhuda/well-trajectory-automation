from math import floor
from pyproj import Transformer

def utm_epsg(lat, lon):
    zone = int(floor((lon + 180.0) / 6.0)) + 1
    return (32600 if lat >= 0 else 32700) + zone

def latlon_to_utm(lat, lon):
    epsg = utm_epsg(lat, lon)
    e, n = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True).transform(lon, lat)
    return e, n, epsg
