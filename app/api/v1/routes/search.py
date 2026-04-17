import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.search import (
    SearchCreateRequest,
    SearchStatusResponse,
    SearchResultResponse
)
from app.models.search_request import SearchRequest
from app.models.lawyer_record import LawyerRecord
from app.utils.enums import SearchStatus
from app.tasks.search_tasks import process_search_task

router = APIRouter()


@router.post("/search")
def create_search(request: SearchCreateRequest, db: Session = Depends(get_db)):
    task_id = str(uuid.uuid4())

    new_search = SearchRequest(
        task_id=task_id,
        baro=request.baro,
        sicil_no=request.sicil_no,
        status=SearchStatus.QUEUED
    )

    db.add(new_search)
    db.commit()
    db.refresh(new_search)

    process_search_task.delay(task_id)

    return {
        "task_id": task_id,
        "status": new_search.status.value,
        "message": "Search request created and queued"
    }


@router.get("/search/{task_id}", response_model=SearchStatusResponse)
def get_search_status(task_id: str, db: Session = Depends(get_db)):
    search_request = db.query(SearchRequest).filter(SearchRequest.task_id == task_id).first()

    if not search_request:
        raise HTTPException(status_code=404, detail="Search request not found")

    lawyer_record = db.query(LawyerRecord).filter(
        LawyerRecord.search_request_id == search_request.id
    ).first()

    result = None
    if lawyer_record:
        result = SearchResultResponse(
            full_name=lawyer_record.full_name,
            baro_name=lawyer_record.baro_name,
            sicil_no=lawyer_record.sicil_no,
            registration_status=lawyer_record.registration_status
        )

    return SearchStatusResponse(
        task_id=search_request.task_id,
        status=search_request.status.value,
        baro=search_request.baro,
        sicil_no=search_request.sicil_no,
        error_message=search_request.error_message,
        result=result
    )