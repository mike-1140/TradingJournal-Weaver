# corporate_utils.py
# Corporate-Action-Typen (IBKR-Feld "type") nur an einer Stelle

SPLIT_TYPES = {"RS",  # "REVERSE_SPLIT"
               "SS",  # "STOCK_SPLIT"
               "FS"  # "FORWARD_SPLIT"
               }

# Neue ISIN/CUSIP bzw. neues Kürzel, Bestand unverändert (z. B. OMEX → AOMC) —
# wird als Umbuchung der offenen Tranchen verarbeitet, nicht als Verkauf + Neukauf
SYMBOL_CHANGE_TYPES = {"IC"}

# Übernahme (Fusion). Nur Bargeld (nur Zeilen mit negativer Menge je actionID) → normaler
# Schließ-Trade; gegen Aktien (+ ggf. Bargeld, zusätzlich eine Zeile mit positiver Menge) →
# Umbuchung auf das neue Papier wie bei IC (process_stock_merger)
CASH_MERGER_TYPES = {"TC"}

# Alle Typen, die process_ibkr_trades.py kennt. Unbekannte Typen halten die
# Verarbeitung des Environments an, statt still falsch zu buchen.
KNOWN_CORPORATE_ACTION_TYPES = SPLIT_TYPES | SYMBOL_CHANGE_TYPES | CASH_MERGER_TYPES


def get_split_info(trade_type):
    """Gibt den Typ zurück, wenn es ein Split ist, sonst None."""
    return trade_type if trade_type in SPLIT_TYPES else None


def is_corporate_action(action_id) -> bool:
    """True, wenn die Raw-Zeile aus einer CorporateAction stammt (actionID gesetzt, nicht '0')."""
    if action_id is None:
        return False
    text = str(action_id).strip()
    return text not in ("", "0", "nan", "None")


def corporate_action_type(row) -> str | None:
    """
    Typ einer CorporateAction-Rohzeile (Spalte split_type, seit 2026-12-21 für alle Typen
    befüllt, vorher nur für Splits). None bei normalen Trades oder fehlendem Typ.
    """
    if not is_corporate_action(row.get("actionID")):
        return None
    value = row.get("split_type")
    if value is None:
        return None
    text = str(value).strip()
    return None if text in ("", "nan", "None") else text
