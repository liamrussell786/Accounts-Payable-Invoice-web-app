from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Reviewer
from app.schemas import ReviewerCreate, ReviewerOut

router = APIRouter(prefix="/reviewers", tags=["reviewers"])


@router.get("", response_model=list[ReviewerOut])
def list_reviewers(db: Session = Depends(get_db)):
    return db.query(Reviewer).order_by(Reviewer.name).all()


@router.post("", response_model=ReviewerOut, status_code=201)
def create_reviewer(payload: ReviewerCreate, db: Session = Depends(get_db)):
    reviewer = Reviewer(**payload.model_dump())
    db.add(reviewer)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="A reviewer with this email already exists") from exc
    db.refresh(reviewer)
    return reviewer
