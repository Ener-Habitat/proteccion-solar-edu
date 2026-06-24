"""Tests de los presets de ciudades (data/cities.py)."""

from data.cities import CITIES, CUSTOM, DEFAULT_KEY, city_lat, select_choices


def test_default_key_is_a_real_city():
    assert DEFAULT_KEY in {key for key, _name, _lat in CITIES}


def test_city_lat_roundtrip_and_unknown():
    for key, _name, lat in CITIES:
        assert city_lat(key) == lat
    assert city_lat(CUSTOM) is None
    assert city_lat("no-existe") is None


def test_latitudes_within_mexico_range():
    # México continental va de ~14.5° a ~32.7° N; los presets deben caer dentro.
    for _key, _name, lat in CITIES:
        assert 14.0 <= lat <= 33.0


def test_select_choices_show_latitude_and_include_custom():
    choices = select_choices()
    # Cada ciudad aparece con su latitud en la etiqueta ("… — NN.NN° N").
    for key, _name, lat in CITIES:
        assert key in choices
        assert f"{lat:.2f}" in choices[key]
        assert "°" in choices[key]
    # La opción "Personalizado" existe y no es una ciudad.
    assert CUSTOM in choices
    assert city_lat(CUSTOM) is None


def test_cities_ordered_north_to_south():
    lats = [lat for _key, _name, lat in CITIES]
    assert lats == sorted(lats, reverse=True)
