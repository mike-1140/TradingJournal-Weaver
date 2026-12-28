# Regressionstests Corporate Actions (2026-12-21): Die Umbenennung OMEX -> AOMC (IBKR-Typ IC,
# neue ISIN) wurde als Verkauf + Neukauf zum Preis 0 verbucht -- Kampagne mit -200 Verlust
# geschlossen, neue AOMC-Tranche ohne tradeID und Einstand 0. Der spaetere Verkauf aus der
# Options-Ausuebung brach dann mit "Missing required field: tradeID" ab. Dazu wanderte die
# angepasste Option (Basiswert OMEX1) in eine eigene Kampagne. Unbekannte Typen stoppen jetzt.

import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import datetime
from decimal import Decimal

import pandas as pd

from src.config import TABLE_TRADES_RAW
from src.parsers.day_trade_processor import extract_corporateaction_for_db
from src.parsers.inventory_tracker import InventoryTracker
from src.process_ibkr_trades import (_campaign_row, _handle_symbol_change, find_unknown_corporate_actions,
                                     process_raw_trade, process_symbol_change)
from src.trade_schemas import ClosedTradeSchema
from src.utils.corporate_utils import SYMBOL_CHANGE_TYPES, corporate_action_type
from tests.conftest import DummyLogger, FakeInventoryTracker, FakeTradeRepository


class _Repo(FakeTradeRepository):
    """FakeTradeRepository plus die Methoden, die Umbenennung und Kampagnen-Abgleich brauchen."""

    def __init__(self):
        super().__init__()
        self.renamed_underlyings = []

    def get_open_trades(self, asset_category, symbol, conid=None):
        found = super().get_open_trades(asset_category, symbol)
        if not found and conid:
            found = self.get_open_trades_by_conid(asset_category, conid)
        return found

    def get_open_trades_by_conid(self, asset_category, conid):
        return [t for t in self._open_trades
                if t["assetCategory"] == asset_category and str(t.get("conid")) == str(conid)
                and t["processed"] == 0]

    def update_open_trade(self, updates):
        for t in self._open_trades:
            if t["id"] == updates["id"]:
                t.update({k: v for k, v in updates.items() if k != "id"})

    def rename_open_underlying(self, old_symbol, new_symbol):
        self.renamed_underlyings.append((old_symbol, new_symbol))
        for t in self._open_trades:
            if t.get("underlyingSymbol") == old_symbol and t["processed"] == 0:
                t["underlyingSymbol"] = new_symbol


class _RenameTracker(FakeInventoryTracker):
    def __init__(self):
        super().__init__()
        self.renamed = []

    def rename_symbol(self, old_symbol, new_symbol):
        self.renamed.append((old_symbol, new_symbol))
        return 370


def _ca_leg(**fields):
    base = {"assetCategory": "STK", "actionID": "180708511", "split_type": "IC",
            "dateTime": datetime(2026, 12, 10)}
    base.update(fields)
    return base


def _seed_omex(repo):
    # Stand nach dem Reverse Split 1:25: 16 Aktien, Einstand 12,50 je Aktie (400 x 0,50)
    repo.seed_open_trade(
        symbol="OMEX", underlyingSymbol="OMEX", assetCategory="STK", conid="222868390",
        quantity=Decimal("16"), tradePrice=Decimal("12.5"), netCash=Decimal("-202.0012"),
        proceeds=Decimal("-200"), ibCommission=Decimal("-2.0012"),
        dateTime=datetime(2026, 10, 26, 15, 12, 35), buySell="BUY", currency="USD",
        fxRateToBase=Decimal("1"), tradeID="1903950470",
    )
    repo.seed_open_trade(
        symbol="OMEX  261218P00001500", underlyingSymbol="OMEX", assetCategory="OPT", conid="874439024",
        quantity=Decimal("1"), tradePrice=Decimal("1.35"), dateTime=datetime(2026, 10, 27, 9, 30, 31),
        putCall="P", strike=Decimal("1.5"), tradeID="1904511318",
    )


class TestImportTraegtJedenTyp:
    def _parse(self, ca_type, symbol="AOMC", quantity="16"):
        stmt = ET.fromstring(
            f'<FlexStatement><CorporateActions><CorporateAction assetCategory="STK" symbol="{symbol}" '
            f'conid="953728315" underlyingSymbol="{symbol}" multiplier="1" reportDate="10/12/2026" '
            f'quantity="{quantity}" type="{ca_type}" actionID="180708511" currency="USD"/>'
            f'</CorporateActions></FlexStatement>')
        return extract_corporateaction_for_db(stmt, DummyLogger()).iloc[0]

    def test_umbenennung_ist_als_ic_erkennbar(self):
        # Regressionstest: split_type war fuer alles ausser Splits leer -> IC nicht erkennbar
        row = self._parse("IC")
        assert row["split_type"] == "IC"
        assert not row["is_split"]
        assert corporate_action_type(row) in SYMBOL_CHANGE_TYPES

    def test_split_bleibt_split(self):
        row = self._parse("RS")
        assert row["split_type"] == "RS"
        assert row["is_split"]


class TestUnbekannteTypenStoppen:
    def test_nur_unbekannte_und_typlose_corporate_actions_werden_gemeldet(self):
        df = pd.DataFrame([
            {"symbol": "AOMC", "actionID": "1", "split_type": "IC"},
            {"symbol": "CBZ", "actionID": "2", "split_type": "TC"},
            {"symbol": "OMEX", "actionID": "3", "split_type": "RS"},
            {"symbol": "XYZ", "actionID": "4", "split_type": "SO"},     # Spin-off: unbekannt
            {"symbol": "ALT", "actionID": "5", "split_type": None},     # vor dem Fix importiert
            {"symbol": "WDAY", "actionID": "0", "split_type": None},    # normaler Trade
        ])

        assert list(find_unknown_corporate_actions(df)["symbol"]) == ["XYZ", "ALT"]

    def test_ohne_corporate_actions_nichts_zu_melden(self):
        df = pd.DataFrame([{"symbol": "WDAY", "actionID": "0", "split_type": None}])
        assert find_unknown_corporate_actions(df).empty


class TestUmbenennung:
    def test_paar_wird_erst_komplett_markiert(self):
        repo, buffer = _Repo(), defaultdict(list)
        new = _ca_leg(id=767, symbol="AOMC", quantity=Decimal("16"))
        old = _ca_leg(id=766, symbol="OMEX", quantity=Decimal("-16"))

        assert _handle_symbol_change(new, buffer, repo, TABLE_TRADES_RAW) is None
        assert repo.processed == []
        assert _handle_symbol_change(old, buffer, repo, TABLE_TRADES_RAW) == (old, new)
        assert sorted(repo.processed) == [(TABLE_TRADES_RAW, 766), (TABLE_TRADES_RAW, 767)]

    def test_tranchen_behalten_einstand_und_trade_id(self):
        repo, tracker = _Repo(), _RenameTracker()
        _seed_omex(repo)

        process_symbol_change(repo, tracker,
                              _ca_leg(symbol="OMEX", conid="939494125", quantity=Decimal("-16")),
                              _ca_leg(symbol="AOMC", underlyingSymbol="AOMC", conid="953728315",
                                      quantity=Decimal("16")))

        stock, option = repo._open_trades
        assert (stock["symbol"], stock["conid"], stock["underlyingSymbol"]) == ("AOMC", "953728315", "AOMC")
        assert stock["tradeID"] == "1903950470"
        assert stock["tradePrice"] == Decimal("12.5")
        assert stock["quantity"] == Decimal("16")
        assert option["underlyingSymbol"] == "AOMC"
        assert tracker.renamed == [("OMEX", "AOMC")]
        assert tracker.ledger_calls == []   # kein Cash, kein Bestand -> kein Ledger-Eintrag

    def test_verkauf_nach_umbenennung_schliesst_mit_trade_id(self):
        # Regressionstest fuer den Absturz: Verkauf aus der Ausuebung des 1,5er-Puts
        repo, tracker = _Repo(), _RenameTracker()
        _seed_omex(repo)
        process_symbol_change(repo, tracker,
                              _ca_leg(symbol="OMEX", quantity=Decimal("-16")),
                              _ca_leg(symbol="AOMC", conid="953728315", quantity=Decimal("16")))

        sell = {
            "id": 770, "symbol": "AOMC", "underlyingSymbol": "AOMC", "assetCategory": "STK",
            "quantity": Decimal("-4"), "buySell": "SELL", "tradePrice": Decimal("37.5"),
            "netCash": Decimal("149.99691"), "proceeds": Decimal("150"), "ibCommission": Decimal("-0.00309"),
            "dateTime": datetime(2026, 12, 18, 16, 20), "conid": "953728315", "currency": "USD",
            "fxRateToBase": Decimal("1"), "tradeID": "1955093459", "status": None,
        }
        process_raw_trade(DummyLogger(), sell, repo, tracker, campaign_id=370)

        [closed] = repo.closed_trades
        assert ClosedTradeSchema.validate(closed) == []
        assert closed["tradeIDOpen"] == "1903950470"
        assert closed["tradePriceOpen"] == Decimal("12.5")


class TestOptionBleibtInDerKampagne:
    def test_angepasste_option_folgt_der_offenen_tranche(self):
        # Regressionstest: Basiswert OMEX1 haette eine eigene Kampagne erzeugt
        repo = _Repo()
        _seed_omex(repo)
        repo.rename_open_underlying("OMEX", "AOMC")
        row = {"assetCategory": "OPT", "symbol": "AOMC1 261218P00001500", "underlyingSymbol": "OMEX1",
               "conid": "874439024"}

        assert _campaign_row(row, repo)["underlyingSymbol"] == "AOMC"
        assert row["underlyingSymbol"] == "OMEX1"   # Original unveraendert

    def test_neue_option_und_aktie_unveraendert(self):
        repo = _Repo()
        option = {"assetCategory": "OPT", "underlyingSymbol": "ABC", "conid": "1"}
        stock = {"assetCategory": "STK", "symbol": "ABC", "conid": "2"}

        assert _campaign_row(option, repo) is option
        assert _campaign_row(stock, repo) is stock


class _Db:
    def __init__(self):
        self.writes = []

    def execute_write(self, sql, params):
        self.writes.append((sql, params))


def _tracker(holdings):
    tracker = object.__new__(InventoryTracker)   # ohne __init__: kein DB-Zugriff
    tracker.holdings = holdings
    tracker.db_conn = _Db()
    tracker.db_logger = DummyLogger()
    tracker.table_prefix = "mike_"
    return tracker


class TestKampagneLaeuftWeiter:
    def test_kampagne_wechselt_auf_das_neue_kuerzel(self):
        tracker = _tracker({"OMEX": {"campaign_id": 370, "shares": Decimal("16")}})

        assert tracker.rename_symbol("OMEX", "AOMC") == 370
        assert "OMEX" not in tracker.holdings
        assert tracker.holdings["AOMC"]["shares"] == Decimal("16")
        [(sql, params)] = tracker.db_conn.writes
        assert "mike_trading_campaigns" in sql and params == {"symbol": "AOMC", "id": 370}

    def test_bestehende_kampagne_unter_neuem_kuerzel_wird_nicht_ueberschrieben(self):
        tracker = _tracker({"OMEX": {"campaign_id": 370}, "AOMC": {"campaign_id": 400}})

        assert tracker.rename_symbol("OMEX", "AOMC") is None
        assert tracker.holdings["AOMC"]["campaign_id"] == 400
        assert tracker.db_conn.writes == []


class TestUebernahmeGegenBargeld:
    # Regressionstest (2026-12-28): Bei TC (CBZ, 55 $ je Aktie) fehlte der Erloes im Ledger
    # (netcash 0) und die Buchung hiess STK_BUY_CLOSE statt STK_SELL_CLOSE.
    def _tc_row(self):
        stmt = ET.fromstring(
            '<FlexStatement><CorporateActions><CorporateAction assetCategory="STK" symbol="CBZ" '
            'conid="1234" underlyingSymbol="CBZ" multiplier="1" reportDate="03/11/2026" '
            'quantity="-182" proceeds="10010" type="TC" actionID="177825328" currency="USD" '
            'fxRateToBase="0.89352"/></CorporateActions></FlexStatement>')
        return extract_corporateaction_for_db(stmt, DummyLogger()).iloc[0].to_dict()

    def test_import_traegt_abfindung_richtung_und_preis(self):
        row = self._tc_row()
        assert row["netCash"] == Decimal("10010")
        assert row["buySell"] == "SELL"
        assert row["tradePrice"] == Decimal("55")

    def test_uebernahme_bucht_verkauf_mit_erloes(self):
        repo, tracker = _Repo(), FakeInventoryTracker()
        repo.seed_open_trade(
            symbol="CBZ", assetCategory="STK", conid="1234", quantity=Decimal("182"),
            tradePrice=Decimal("54.94"), netCash=Decimal("-10000.0805"), proceeds=Decimal("-9999.08"),
            ibCommission=Decimal("-1.0005"), dateTime=datetime(2026, 10, 20), buySell="BUY",
            currency="USD", fxRateToBase=Decimal("0.9"), tradeID="T1",
        )
        row = self._tc_row()
        row.update(id=752, status=None)

        process_raw_trade(DummyLogger(), row, repo, tracker, campaign_id=348)

        [closed] = repo.closed_trades
        assert closed["netCashClose"] == Decimal("10010")
        assert closed["closedBy"] == "SELL"
        assert closed["profit"] == Decimal("10.92")
        [ledger] = tracker.ledger_calls
        assert ledger["action"] == "STK_SELL_CLOSE"
        assert ledger["netcash"] == Decimal("10010")


from src.process_ibkr_trades import classify_mergers, process_stock_merger  # noqa: E402
import pytest  # noqa: E402


class _MergerTracker(_RenameTracker):
    def __init__(self):
        super().__init__()
        self.holdings = {"MITT": {"campaign_id": 329, "shares": Decimal("134")}}

    def rename_symbol(self, old_symbol, new_symbol):
        self.renamed.append((old_symbol, new_symbol))
        return 329


def _merger_legs():
    old = {"id": 773, "actionID": "180979240", "split_type": "TC", "assetCategory": "STK", "symbol": "CHMI",
           "conid": "111", "quantity": Decimal("-134"), "proceeds": Decimal("124.62"), "currency": "USD",
           "fxRateToBase": Decimal("0.95"), "dateTime": datetime(2026, 12, 22)}
    new = {"id": 774, "actionID": "180979240", "split_type": "TC", "assetCategory": "STK", "symbol": "MITT",
           "underlyingSymbol": "MITT", "conid": "222", "quantity": Decimal("41.0442"),
           "proceeds": Decimal("0"), "dateTime": datetime(2026, 12, 22)}
    return old, new


class TestUebernahmeGegenAktien:
    # Regressionstest (2026-12-28): CHMI -> MITT (Aktien + 0,93 $ je Aktie) lief als Verkauf fuer
    # 124,62 $ (falscher Verlust -266,66) und MITT mit Einstand 0 ohne tradeID.
    def test_einordnung_nach_zeilen_je_action_id(self):
        old, new = _merger_legs()
        df = pd.DataFrame([
            old, new,
            {"actionID": "2", "split_type": "TC", "assetCategory": "STK", "symbol": "CBZ", "quantity": Decimal("-182")},
            {"actionID": "3", "split_type": "TC", "assetCategory": "STK", "symbol": "A", "quantity": Decimal("-10")},
            {"actionID": "3", "split_type": "TC", "assetCategory": "STK", "symbol": "B", "quantity": Decimal("5")},
            {"actionID": "3", "split_type": "TC", "assetCategory": "STK", "symbol": "C", "quantity": Decimal("2")},
            {"actionID": "0", "split_type": None, "assetCategory": "STK", "symbol": "WDAY", "quantity": Decimal("-1")},
        ])

        stock, problems = classify_mergers(df)

        assert stock == {"180979240"}          # CBZ (nur Bargeld) laeuft normal
        assert len(problems) == 1 and "actionID 3" in problems[0]   # zwei neue Papiere

    def test_tranche_wird_umgebucht_ohne_gewinn(self):
        repo, tracker = _Repo(), _MergerTracker()
        repo.seed_open_trade(
            symbol="CHMI", underlyingSymbol="CHMI", assetCategory="STK", conid="111", quantity=Decimal("134"),
            tradePrice=Decimal("2.92"), netCash=Decimal("-392.2804"), proceeds=Decimal("-391.28"),
            ibCommission=Decimal("-1.0004"), dateTime=datetime(2026, 8, 17), tradeID="1810860831",
        )

        process_stock_merger(repo, tracker, *_merger_legs())

        [t] = repo._open_trades
        assert (t["symbol"], t["conid"], t["tradeID"]) == ("MITT", "222", "1810860831")
        assert t["quantity"] == Decimal("41.0442")
        assert t["netCash"] == Decimal("-267.6604")       # Einstand minus Barausgleich
        assert t["proceeds"] == Decimal("-266.66")
        assert t["dateTime"] == datetime(2026, 8, 17)
        [ledger] = tracker.ledger_calls
        assert ledger["action"] == "STOCK_MERGER"
        assert ledger["netcash"] == Decimal("124.62") and ledger["pnl"] == 0
        assert ledger["quantity"] == Decimal("-92.9558")
        assert tracker.holdings["MITT"]["shares"] == Decimal("41.0442")
        assert repo.closed_trades == []                   # kein Verkauf, kein P&L

    def test_abweichender_bestand_wird_nicht_verbucht(self):
        repo, tracker = _Repo(), _MergerTracker()
        repo.seed_open_trade(symbol="CHMI", assetCategory="STK", conid="111", quantity=Decimal("100"),
                             tradePrice=Decimal("2.92"), netCash=Decimal("-292"), proceeds=Decimal("-292"))

        with pytest.raises(ValueError, match="offener Bestand 100"):
            process_stock_merger(repo, tracker, *_merger_legs())
        assert repo._open_trades[0]["symbol"] == "CHMI"

    def test_neue_aktie_behaelt_preis_und_pruefsumme(self):
        # Preis bleibt "0.0" wie vor dem Fix — sonst aendert sich die Pruefsumme und alte XMLs
        # wuerden doppelt importiert
        stmt = ET.fromstring(
            '<FlexStatement><CorporateActions><CorporateAction assetCategory="STK" symbol="MITT" '
            'conid="222" multiplier="1" reportDate="22/12/2026" quantity="41.0442" proceeds="0" '
            'type="TC" actionID="180979240" currency="USD"/></CorporateActions></FlexStatement>')
        row = extract_corporateaction_for_db(stmt, DummyLogger()).iloc[0]
        assert str(row["tradePrice"]) == "0.0"
