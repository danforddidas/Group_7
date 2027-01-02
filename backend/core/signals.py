from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Student, Supervisor


@receiver(post_save, sender=Student)
def student_registered(sender, instance, created, **kwargs):
    if created:
        from .assignment import assign_student
        assign_student(instance)


@receiver(post_save, sender=Supervisor)
def supervisor_added(sender, instance, created, **kwargs):
    if created:
        from .assignment import assign_waiting
        assign_waiting(instance.department.school)