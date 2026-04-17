import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey
from sqlalchemy.sql import func

from app.core.database import Base


class LawyerRecord(Base):
    __tablename__ = "lawyer_records"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))

    search_request_id = Column(String, ForeignKey("search_requests.id"))

    full_name = Column(String)
    baro_name = Column(String)
    sicil_no = Column(String)
    registration_status = Column(String)

    raw_payload = Column(String)

    fetched_at = Column(DateTime(timezone=True), server_default=func.now())