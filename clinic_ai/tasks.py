from celery import shared_task
from .knowledge import ingest


@shared_task(ignore_result=True)
def ingest_knowledge(document_id):
    ingest(document_id)
