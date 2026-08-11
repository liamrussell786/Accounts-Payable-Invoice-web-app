from sqlalchemy.orm import Session

from app.models import Reviewer


def get_business_owner(db: Session, department_id: int) -> Reviewer | None:
    return (
        db.query(Reviewer)
        .filter(Reviewer.department_id == department_id, Reviewer.is_business_owner.is_(True))
        .first()
    )
