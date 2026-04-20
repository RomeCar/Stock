from app.services.brokers.ig.mapper import ig_instrument_key
from app.services.brokers.saxo.mapper import saxo_instrument_key


def test_saxo_instrument_key_is_stable_and_namespaced():
    assert saxo_instrument_key("Stock", 211) == "saxo:Stock:211"
    # Repeated calls are deterministic.
    assert saxo_instrument_key("Stock", 211) == saxo_instrument_key("Stock", 211)


def test_saxo_instrument_key_handles_none_asset_type():
    assert saxo_instrument_key(None, 999) == "saxo:UNKNOWN:999"


def test_ig_instrument_key_namespace_prevents_collision_with_saxo():
    assert ig_instrument_key("IX.D.ASX.IFA.IP").startswith("ig:")
    assert ig_instrument_key("IX.D.ASX.IFA.IP") != saxo_instrument_key("Index", "IX.D.ASX.IFA.IP")
