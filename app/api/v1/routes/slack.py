import json
from urllib.parse import parse_qs

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.search_request import SearchRequest
from app.models.lawyer_record import LawyerRecord
from app.services.slack_service import SlackService
from app.utils.enums import SearchStatus

router = APIRouter()


@router.post("/slack/interactions")
async def handle_slack_interactions(request: Request, db: Session = Depends(get_db)):
    body = await request.body()
    parsed = parse_qs(body.decode())
    payload_str = parsed.get("payload", [None])[0]

    if not payload_str:
        raise HTTPException(status_code=400, detail="Missing Slack payload")

    payload = json.loads(payload_str)

    actions = payload.get("actions", [])
    if not actions:
        raise HTTPException(status_code=400, detail="No actions found")

    action = actions[0]
    action_id = action.get("action_id")
    task_id = action.get("value")
    response_url = payload.get("response_url")

    user = payload.get("user", {})
    username = user.get("username") or user.get("name") or "slack_user"

    slack_service = SlackService()

    search_request = (
        db.query(SearchRequest)
        .filter(SearchRequest.task_id == task_id)
        .first()
    )

    if not search_request:
        raise HTTPException(status_code=404, detail="Search request not found")

    if search_request.status != SearchStatus.PENDING_MANUAL:
        slack_service.update_interaction_message(
            response_url=response_url,
            text="Task already processed",
            blocks=[
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": (
                            f"ℹ️ *Task zaten işlenmiş*\n"
                            f"*Task ID:* `{task_id}`\n"
                            f"*Mevcut Durum:* `{search_request.status}`"
                        ),
                    },
                }
            ],
        )
        return {"ok": True}

    if action_id == "approve_task":
        lawyer_record = LawyerRecord(
            search_request_id=search_request.id,
            full_name="Manually Approved via Slack",
            baro_name=search_request.baro,
            sicil_no=search_request.sicil_no,
            registration_status="Aktif",
            raw_payload="approved via slack",
        )
        db.add(lawyer_record)

        search_request.status = SearchStatus.COMPLETED
        search_request.error_message = None
        search_request.approved_by = username
        db.commit()

        slack_service.update_interaction_message(
            response_url=response_url,
            text="Task approved",
            blocks=[
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": (
                            f"✅ *Onaylandı*\n"
                            f"*Task ID:* `{task_id}`\n"
                            f"*Baro:* {search_request.baro}\n"
                            f"*Sicil No:* {search_request.sicil_no}\n"
                            f"*Ad Soyad:* Manually Approved via Slack\n"
                            f"*Onaylayan:* {username}"
                        ),
                    },
                }
            ],
        )

        return {"ok": True}

    if action_id == "reject_task":
        search_request.status = SearchStatus.REJECTED
        search_request.error_message = "Rejected via Slack"
        search_request.rejected_by = username
        db.commit()

        slack_service.update_interaction_message(
            response_url=response_url,
            text="Task rejected",
            blocks=[
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": (
                            f"❌ *Reddedildi*\n"
                            f"*Task ID:* `{task_id}`\n"
                            f"*Baro:* {search_request.baro}\n"
                            f"*Sicil No:* {search_request.sicil_no}\n"
                            f"*Reddeden:* {username}"
                        ),
                    },
                }
            ],
        )

        return {"ok": True}

    raise HTTPException(status_code=400, detail="Unknown action")