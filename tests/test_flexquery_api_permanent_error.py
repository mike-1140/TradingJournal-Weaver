# Regressionstest: Bei einem dauerhaften IBKR-Fehler (z.B. 1011 "Service account is inactive",
# gelöschter Account) brach der Abruf zwar sofort ab, die Meldung lautete aber "(Versuch 1/5, ...)"
# und klang so, als kämen noch vier weitere Versuche. Jetzt: genau eine Anfrage, kein "Versuch"
# im Text, stattdessen der Hinweis auf IBKR_FLEX_QUERIES. Läuft ohne Netzwerk.

import pytest

from src import get_flexquery_api as api


class _Logger:
    def info(self, *args):
        pass

    def warning(self, *args):
        pass

    def error(self, *args):
        pass


class _Resp:
    status_code = 200

    def __init__(self, text):
        self.text = text

    def raise_for_status(self):
        pass


_INACTIVE = (
    "<FlexStatementResponse><Status>Fail</Status><ErrorCode>1011</ErrorCode>"
    "<ErrorMessage>Service account is inactive.</ErrorMessage></FlexStatementResponse>"
)


@pytest.fixture
def calls(monkeypatch):
    calls = []

    def fake_get(url, params=None, timeout=None):
        calls.append(url)
        return _Resp(_INACTIVE)

    monkeypatch.setattr(api._session, "get", fake_get)
    monkeypatch.setattr(api.time, "sleep", lambda s: pytest.fail("bei dauerhaftem Fehler wird nicht gewartet"))
    return calls


def _assert_meldung(text):
    assert "[1011]" in text
    assert "Service account is inactive." in text
    assert "Versuch" not in text
    assert "keine Wiederholung" in text
    assert "IBKR_FLEX_QUERIES" in text


def test_send_request_dauerhafter_fehler(calls):
    with pytest.raises(RuntimeError) as exc:
        api._send_request("token", "1592917", _Logger())

    assert len(calls) == 1
    assert str(exc.value).startswith("SendRequest fehlgeschlagen")
    _assert_meldung(str(exc.value))


def test_get_statement_dauerhafter_fehler(calls):
    with pytest.raises(RuntimeError) as exc:
        api._get_statement("token", "ref", "https://example.invalid/GetStatement", "1592917", _Logger())

    assert len(calls) == 1
    assert str(exc.value).startswith("GetStatement fehlgeschlagen")
    _assert_meldung(str(exc.value))
