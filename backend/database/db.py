from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String, Text, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from ml.paths import ROOT

DB_PATH = ROOT / "backend" / "database" / "onionguard.sqlite"
engine = create_engine(f"sqlite:///{DB_PATH}", future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


class AnalysisHistory(Base):
    __tablename__ = "analysis_history"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    kind: Mapped[str] = mapped_column(String(32))
    payload_json: Mapped[str] = mapped_column(Text)


class BatchRecord(Base):
    __tablename__ = "batches"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    batch_id: Mapped[str] = mapped_column(String(64))
    variety: Mapped[str] = mapped_column(String(64), nullable=True)
    quantity_kg: Mapped[float] = mapped_column(Float)
    market: Mapped[str] = mapped_column(String(64), nullable=True)
    current_price: Mapped[float] = mapped_column(Float, nullable=True)
    n_images: Mapped[int] = mapped_column(Integer, default=0)
    defective_pct: Mapped[float] = mapped_column(Float, nullable=True)
    avg_quality: Mapped[float] = mapped_column(Float, nullable=True)
    risk: Mapped[str] = mapped_column(String(32), nullable=True)


def init_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(engine)
