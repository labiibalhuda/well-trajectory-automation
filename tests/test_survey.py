from backend.core.survey import min_curvature_step

def test_vertical():
    s = min_curvature_step(0, 0, 0, 30, 0, 0, 30)
    assert abs(s["dTVD"] - 30) < 1e-9
    assert abs(s["dN"]) < 1e-9
    assert abs(s["dE"]) < 1e-9

def test_dls_build():
    s = min_curvature_step(0, 0, 0, 30, 3, 0, 30)
    assert abs(s["dls"] - 3.0) < 1e-6

def test_integrate_vertical():
    from backend.core.survey import integrate_survey
    out = integrate_survey([{"md": 0, "inc": 0, "azi": 0}, {"md": 30, "inc": 0, "azi": 0}])
    assert abs(out[-1]["tvd"] - 30) < 1e-9

def test_azimuth_wrap():
    from backend.core.survey import min_curvature_step
    s = min_curvature_step(0, 90, 359, 30, 90, 1, 30)
    assert abs(s["dls"] - 2.0) < 0.01
    assert s["dN"] > 0
    assert abs(s["dE"]) < 1e-9

def test_vertical_well_zero_disp():
    from backend.core.survey import integrate_survey
    out = integrate_survey([{"md": 0, "inc": 0, "azi": 0}, {"md": 100, "inc": 0, "azi": 0}])
    assert out[-1]["north"] == 0 and out[-1]["east"] == 0
    assert abs(out[-1]["tvd"] - 100) < 1e-9
