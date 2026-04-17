from sqlalchemy.orm import Session

from app.core.celery_app import celery
from app.core.database import SessionLocal
from app.core.config import settings
from app.models.search_request import SearchRequest
from app.models.lawyer_record import LawyerRecord
from app.utils.enums import SearchStatus
from app.services.scraper_service import LawyerScraperService
from app.services.slack_service import SlackService


@celery.task(name="app.tasks.search_tasks.process_search_task")
def process_search_task(task_id: str):
    db: Session = SessionLocal()
    search_request = None

    try:
        search_request = (
            db.query(SearchRequest)
            .filter(SearchRequest.task_id == task_id)
            .first()
        )

        if not search_request:
            return

        search_request.status = SearchStatus.PROCESSING
        db.commit()
        db.refresh(search_request)

        # Demo / hızlı manuel akış
        if settings.fast_manual_review:
            search_request.status = SearchStatus.PENDING_MANUAL
            search_request.error_message = "Manual review required"
            db.commit()
            db.refresh(search_request)

            slack_service = SlackService()
            slack_service.send_manual_review_message(
                task_id=search_request.task_id,
                baro=search_request.baro,
                sicil_no=search_request.sicil_no
            )
            return

        scraper_service = LawyerScraperService()
        scraped_data = scraper_service.scrape_lawyer_data(
            baro=search_request.baro,
            sicil_no=search_request.sicil_no
        )

        lawyer_record = LawyerRecord(
            search_request_id=search_request.id,
            full_name=scraped_data["full_name"],
            baro_name=scraped_data["baro_name"],
            sicil_no=scraped_data["sicil_no"],
            registration_status=scraped_data["registration_status"],
            raw_payload=scraped_data["raw_payload"]
        )

        db.add(lawyer_record)
        search_request.status = SearchStatus.COMPLETED
        search_request.error_message = None
        db.commit()
        db.refresh(search_request)

    except Exception as e:
        if search_request:
            error_text = str(e)

            if (
                "Cloudflare" in error_text
                or "captcha" in error_text.lower()
                or "Just a moment" in error_text
                or "Bir dakika lütfen" in error_text
            ):
                search_request.status = SearchStatus.PENDING_MANUAL
                search_request.error_message = "Manual review required"
                db.commit()
                db.refresh(search_request)

                try:
                    slack_service = SlackService()
                    slack_service.send_manual_review_message(
                        task_id=search_request.task_id,
                        baro=search_request.baro,
                        sicil_no=search_request.sicil_no
                    )
                except Exception as slack_error:
                    print("SLACK DEBUG -> error:", str(slack_error))

            else:
                search_request.status = SearchStatus.FAILED
                search_request.error_message = "Failed to complete search"
                db.commit()

    finally:
        db.close()