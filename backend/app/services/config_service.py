"""Loads the Config table (the direct successor to Rules!B5:B7 plus the
centralised staleness/cutoff constants) into a typed, in-memory snapshot.
Nothing here is hardcoded into any business-logic function — every
threshold is a value read from this table, exactly as the workbook's
"nothing hardcoded outside Rules" principle intended.
"""

from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models import Config


@dataclass(frozen=True)
class AppConfig:
    price_tolerance_pct: Decimal
    qty_tolerance_pct: Decimal
    home_currency: str
    staleness_days: int
    default_cutoff_days: int


def get_app_config(db: Session) -> AppConfig:
    rows = {c.key: c.value for c in db.query(Config).all()}
    return AppConfig(
        price_tolerance_pct=Decimal(rows["price_tolerance_pct"]) / 100,
        qty_tolerance_pct=Decimal(rows["qty_tolerance_pct"]) / 100,
        home_currency=rows["home_currency"],
        staleness_days=int(rows["staleness_days"]),
        default_cutoff_days=int(rows["default_cutoff_days"]),
    )
