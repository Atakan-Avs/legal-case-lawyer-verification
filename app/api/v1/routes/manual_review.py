from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.search_request import SearchRequest
from app.models.lawyer_record import LawyerRecord
from app.schemas.search import ManualApproveRequest, ManualRejectRequest
from app.utils.enums import SearchStatus

router = APIRouter()


@router.get("/admin/manual-queue")
def list_manual_queue(db: Session = Depends(get_db)):
    items = (
        db.query(SearchRequest)
        .filter(SearchRequest.status == SearchStatus.PENDING_MANUAL)
        .order_by(SearchRequest.created_at.asc())
        .all()
    )

    return [
        {
            "task_id": item.task_id,
            "baro": item.baro,
            "sicil_no": item.sicil_no,
            "status": item.status.value,
            "error_message": item.error_message,
            "created_at": item.created_at,
        }
        for item in items
    ]


@router.post("/admin/manual-queue/{task_id}/approve")
def approve_manual_task(
    task_id: str,
    payload: ManualApproveRequest,
    db: Session = Depends(get_db),
):
    search_request = (
        db.query(SearchRequest)
        .filter(SearchRequest.task_id == task_id)
        .first()
    )

    if not search_request:
        raise HTTPException(status_code=404, detail="Search request not found")

    if search_request.status != SearchStatus.PENDING_MANUAL:
        raise HTTPException(status_code=400, detail="Task is not pending manual review")

    lawyer_record = LawyerRecord(
        search_request_id=search_request.id,
        full_name=payload.full_name,
        baro_name=search_request.baro,
        sicil_no=search_request.sicil_no,
        registration_status=payload.registration_status,
        raw_payload="manually approved"
    )

    db.add(lawyer_record)
    search_request.status = SearchStatus.COMPLETED
    search_request.error_message = None
    search_request.approved_by = payload.approved_by

    db.commit()
    db.refresh(search_request)

    return {
        "task_id": search_request.task_id,
        "status": search_request.status.value,
        "message": "Task approved manually"
    }


@router.post("/admin/manual-queue/{task_id}/reject")
def reject_manual_task(
    task_id: str,
    payload: ManualRejectRequest,
    db: Session = Depends(get_db),
):
    search_request = (
        db.query(SearchRequest)
        .filter(SearchRequest.task_id == task_id)
        .first()
    )

    if not search_request:
        raise HTTPException(status_code=404, detail="Search request not found")

    if search_request.status != SearchStatus.PENDING_MANUAL:
        raise HTTPException(status_code=400, detail="Task is not pending manual review")

    search_request.status = SearchStatus.REJECTED
    search_request.error_message = payload.reason
    search_request.rejected_by = payload.rejected_by

    db.commit()
    db.refresh(search_request)

    return {
        "task_id": search_request.task_id,
        "status": search_request.status.value,
        "message": "Task rejected manually"
    }