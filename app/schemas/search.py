from typing import Optional
from pydantic import BaseModel


class SearchCreateRequest(BaseModel):
    baro: str
    sicil_no: str


class SearchResultResponse(BaseModel):
    full_name: str
    baro_name: str
    sicil_no: str
    registration_status: str


class SearchStatusResponse(BaseModel):
    task_id: str
    status: str
    baro: str
    sicil_no: str
    error_message: Optional[str] = None
    result: Optional[SearchResultResponse] = None


class ManualApproveRequest(BaseModel):
    full_name: str
    registration_status: str = "Aktif"
    approved_by: str = "admin_user"


class ManualRejectRequest(BaseModel):
    reason: str
    rejected_by: str = "admin_user"