from fastapi import APIRouter

from app.api.v1.routers.activity import router as activity_router
from app.api.v1.routers.attachments import router as attachments_router
from app.api.v1.routers.auth import router as auth_router
from app.api.v1.routers.comments import router as comments_router
from app.api.v1.routers.dashboard import router as dashboard_router
from app.api.v1.routers.notifications import router as notifications_router
from app.api.v1.routers.organizations import router as organizations_router
from app.api.v1.routers.projects import router as projects_router
from app.api.v1.routers.reports import router as reports_router
from app.api.v1.routers.tasks import router as tasks_router
from app.api.v1.routers.users import router as users_router
from app.api.v1.routers.workflow import router as workflow_router

api_v1_router = APIRouter()
api_v1_router.include_router(auth_router)
api_v1_router.include_router(users_router)
api_v1_router.include_router(organizations_router)
api_v1_router.include_router(projects_router)
api_v1_router.include_router(tasks_router)
api_v1_router.include_router(comments_router)
api_v1_router.include_router(attachments_router)
api_v1_router.include_router(activity_router)
api_v1_router.include_router(dashboard_router)
api_v1_router.include_router(notifications_router)
api_v1_router.include_router(reports_router)
api_v1_router.include_router(workflow_router)
