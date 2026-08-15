from celery import shared_task

from .runner import run_crawler_script


@shared_task(name="crawlers.run_crawler_script")
def run_crawler_script_task(run_id):
    return run_crawler_script(run_id)
