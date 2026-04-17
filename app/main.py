from fastapi import FastAPI

from app.core.config import settings
from app.core.database import engine, Base
from app.api.v1.routes.health import router as health_router
from app.api.v1.routes.search import router as search_router
from app.api.v1.routes.manual_review import router as manual_review_router
from app.api.v1.routes.slack import router as slack_router
from app.api.v1.routes.web import router as web_router

from app.models import search_request, lawyer_record


app = FastAPI(title=settings.app_name)

Base.metadata.create_all(bind=engine)

app.include_router(web_router)
app.include_router(health_router, prefix="/api/v1")
app.include_router(search_router, prefix="/api/v1")
app.include_router(manual_review_router, prefix="/api/v1")
app.include_router(slack_router, prefix="/api/v1")