import uuid
from sqlalchemy import Column, String, DateTime, Enum
from sqlalchemy.sql import func

from app.core.database import Base
from app.utils.enums import SearchStatus


class SearchRequest(Base):
    __tablename__ = "search_requests"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    task_id = Column(String, unique=True, nullable=False)

    baro = Column(String, nullable=False)
    sicil_no = Column(String, nullable=False)

    status = Column(Enum(SearchStatus), default=SearchStatus.QUEUED, nullable=False)

    error_message = Column(String, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    approved_by = Column(String, nullable=True)
    rejected_by = Column(String, nullable=True)