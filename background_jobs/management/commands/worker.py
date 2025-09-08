import importlib
import logging
import time
from typing import List

from django.core.management.base import BaseCommand
from django.utils import timezone

from background_jobs.models import Queues, QueueTask, Statues

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Process pending tasks from a specified queue"

    def handle(self, *args, **options):
        while True:
            try:
                tasks = QueueTask.objects.filter(
                    status=Statues.PENDING,
                    scheduled_for__lte=timezone.now(),
                    queue=Queues.NORMAL,
                ).order_by("-scheduled_for")[:20]

                for t in tasks:
                    self.execute_task(t)
            except Exception as ex:
                print(ex)
            finally:
                time.sleep(15 / 1000)

    def execute_task(self, task: QueueTask):
        """Execute a single task"""
        try:
            self.stdout.write(f"Executing task {task.id}")
            task.status = Statues.IN_FLIGHT
            task.save()

            module_name, function_name = task.callable.split(".")
            module = importlib.import_module("background_jobs.tasks." + module_name)

            getattr(module, function_name)(task)

            task.status = Statues.COMPLETE
            task.save()

            logger.info(self.style.SUCCESS(f"Task {task.id} completed successfully"))

        except Exception as e:
            task.status = Statues.FAILED
            task.save()
            logger.error(self.style.ERROR(f"Task {task.id} failed: {str(e)}"))
