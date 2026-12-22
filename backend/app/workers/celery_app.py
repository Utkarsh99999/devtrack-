import logging

from celery import Celery
from celery.schedules import crontab

from app.core.config import get_settings

logger = logging.getLogger("devtrack.celery")
settings = get_settings()

celery_app = Celery(
    "devtrack",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    beat_schedule={
        "deadline-reminders-hourly": {
            "task": "devtrack.send_deadline_reminders",
            "schedule": crontab(minute=0),
        }
    },
)


@celery_app.task(name="devtrack.ping")
def ping_task() -> str:
    """Smoke-test task verifying Celery <-> Redis worker connectivity."""
    return "pong"


@celery_app.task(
    name="devtrack.send_notification_email",
    bind=True,
    max_retries=3,
    default_retry_delay=10,
)
def send_notification_email_task(self, recipient: str, subject: str, body: str) -> dict[str, str]:
    """Simulate async email dispatch with retry semantics (plug SMTP/SES here)."""
    logger.info("Sending email notification to %s | Subject: %s", recipient, subject)
    return {"status": "sent", "recipient": recipient, "subject": subject, "length": str(len(body))}


@celery_app.task(name="devtrack.generate_report")
def generate_report_task(org_id: str, requested_by: str) -> dict[str, str]:
    """Background report generation stub demonstrating Celery job IDs & Redis backend."""
    logger.info("Generating async report for org=%s requested_by=%s", org_id, requested_by)
    return {
        "status": "completed",
        "org_id": org_id,
        "requested_by": requested_by,
        "download_hint": f"/api/v1/reports/organizations/{org_id}/tasks/export-csv",
    }


@celery_app.task(name="devtrack.send_deadline_reminders")
def send_deadline_reminders_task() -> dict[str, str]:
    """Periodic Celery Beat job scanning upcoming deadlines."""
    logger.info("Deadline reminder sweep executed.")
    return {"status": "ok"}
