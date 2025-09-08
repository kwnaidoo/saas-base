from django.db import models
from django.utils import timezone


class Statues(models.TextChoices):
    PENDING = "pending", "pending"
    IN_FLIGHT = "in_flight", "in_flight"
    FAILED = "failed", "failed"
    COMPLETE = "complete", "complete"


class Queues(models.TextChoices):
    HIGH = "high", "high"
    LOW = "low", "low"
    NORMAL = "normal", "normal"


class QueueTask(models.Model):
    job_data = models.JSONField("TASK", default=dict)
    status = models.CharField(max_length=20, choices=Statues, default=Statues.PENDING)
    scheduled_for = models.DateTimeField(default=timezone.now)
    queue = models.CharField(max_length=20, choices=Queues, default=Queues.NORMAL)
    callable = models.CharField(max_length=100, null=False, blank=False)

    @classmethod
    def queueTask(cls, job_data, callable, queue=None, scheduled_for=None):
        if callable is None:
            raise Exception(
                "Callable needs to be a task declared in background_jobs/tasks."
            )

        q = QueueTask()
        q.status = Statues.PENDING
        q.scheduled_for = timezone.now() if scheduled_for is None else scheduled_for
        queue = Queues.NORMAL if queue is None else queue
        q.callable = callable
        q.job_data = job_data
        q.save()
