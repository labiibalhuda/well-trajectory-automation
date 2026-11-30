from backend.core.geodesy import utm_epsg, latlon_to_utm

def test_houston_zone():
    assert utm_epsg(29.76, -95.37) == 32615
    e, n, epsg = latlon_to_utm(29.76, -95.37)
    assert epsg == 32615
    assert e > 0 and n > 0
