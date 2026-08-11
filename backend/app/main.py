from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api import (
    dashboard,
    invoices,
    payment_run,
    queries,
    reconciliation,
    reference,
    reviewers,
    suppliers,
)
from app.database import get_db

app = FastAPI(title="AP Invoice Web App API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(reference.router)
app.include_router(suppliers.router)
app.include_router(reviewers.router)
app.include_router(invoices.router)
app.include_router(queries.router)
app.include_router(payment_run.router)
app.include_router(reconciliation.router)
app.include_router(dashboard.router)


@app.get("/health")
def health(db: Session = Depends(get_db)) -> dict:
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}
