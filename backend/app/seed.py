"""Seeds genuine configuration only — no invoices, decisions, queries, or
reviewers. Mirrors the Rules tab of the workbook plus the two constants
(staleness/cutoff) that were duplicated across formulas there and are
centralised here instead. Safe to re-run: it's idempotent per key/name.
"""

from app.database import SessionLocal
from app.models import ApprovalTier, Config, Currency, Department, PaymentTerm


def seed() -> None:
    db = SessionLocal()
    try:
        _seed_currencies(db)
        _seed_departments(db)
        _seed_payment_terms(db)
        _seed_approval_tiers(db)
        _seed_config(db)
        db.commit()
        print("Seed complete.")
    finally:
        db.close()


def _seed_currencies(db) -> None:
    rows = [("GBP", "British Pound"), ("USD", "US Dollar"), ("EUR", "Euro")]
    for code, name in rows:
        if not db.get(Currency, code):
            db.add(Currency(code=code, name=name))


def _seed_departments(db) -> None:
    names = ["Operations", "Marketing", "IT", "Facilities", "Finance", "Sales"]
    existing = {d.name for d in db.query(Department).all()}
    for name in names:
        if name not in existing:
            db.add(Department(name=name))


def _seed_payment_terms(db) -> None:
    rows = [
        ("Net 30", 30, 0.0, 0),
        ("Net 45", 45, 0.0, 0),
        ("Net 60", 60, 0.0, 0),
        ("2/10 Net 30", 30, 0.02, 10),
    ]
    existing = {p.name for p in db.query(PaymentTerm).all()}
    for name, net_days, discount_pct, discount_days in rows:
        if name not in existing:
            db.add(
                PaymentTerm(
                    name=name,
                    net_days=net_days,
                    discount_pct=discount_pct,
                    discount_days=discount_days,
                )
            )


def _seed_approval_tiers(db) -> None:
    if db.query(ApprovalTier).count() > 0:
        return
    rows = [
        (0, 999.99, 1, False),
        (1000, 9999.99, 2, False),
        (10000, 999999999, 2, True),
    ]
    for min_value, max_value, reviewers_required, owner_signoff in rows:
        db.add(
            ApprovalTier(
                min_value=min_value,
                max_value=max_value,
                reviewers_required=reviewers_required,
                owner_signoff_required=owner_signoff,
            )
        )


def _seed_config(db) -> None:
    rows = {
        "price_tolerance_pct": "0",
        "qty_tolerance_pct": "0",
        "home_currency": "GBP",
        "staleness_days": "5",
        "default_cutoff_days": "7",
    }
    for key, value in rows.items():
        if not db.get(Config, key):
            db.add(Config(key=key, value=value))


if __name__ == "__main__":
    seed()
