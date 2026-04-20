from app.services.brokers.ig import IGBrokerClient
from app.services.brokers.saxo import SaxoBrokerClient


def test_saxo_mock_client_test_connection_ok():
    c = SaxoBrokerClient(mock=True)
    assert c.test_connection().ok is True


def test_ig_mock_client_test_connection_ok():
    c = IGBrokerClient(mock=True)
    assert c.test_connection().ok is True


def test_saxo_mock_fetch_positions_not_empty_and_has_both_sides():
    c = SaxoBrokerClient(mock=True)
    rows = c.fetch_positions()
    assert any(r.side.value == "LONG" for r in rows)
    assert any(r.side.value == "SHORT" for r in rows)


def test_ig_mock_fetch_accounts_returns_multi_currency():
    c = IGBrokerClient(mock=True)
    rows = c.fetch_accounts()
    currencies = {r.base_currency for r in rows}
    assert {"AUD", "DKK"}.issubset(currencies)
