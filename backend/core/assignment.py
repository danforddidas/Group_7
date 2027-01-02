"""Automatic supervisor assignment.

When a student registers, the two LEAST BUSY supervisors of the student's school are
assigned to him. Each supervisor is notified (with the time, and how many students and
groups he now has) and so is the student."""
from django.db.models import Count
from rest_framework import serializers

from .helpers import supervision_counts, when_text
from .models import (
    Notification, ProjectMember, Student, StudentNotification, StudentSupervisor, Supervisor,
)

PER_STUDENT = 2          # supervisors given to each student (the MySQL trigger allows 2 per project)


def _school_of(student):
    return student.programme.department.school


def _load():
    rows = StudentSupervisor.objects.values('supervisor_id').annotate(n=Count('id'))
    return {r['supervisor_id']: r['n'] for r in rows}


def least_busy(school, how_many=PER_STUDENT):
    """Supervisors of this school, the ones with the fewest students first."""
    load = _load()
    sups = list(Supervisor.objects.filter(department__school=school).select_related('user'))
    sups.sort(key=lambda s: (load.get(s.pk, 0), s.pk))
    return sups[:how_many]


def assign_student(student, notify=True):
    """Give a student his supervisors. Does nothing if he already has some."""
    if StudentSupervisor.objects.filter(student=student).exists():
        return []
    school = _school_of(student)
    chosen = least_busy(school)
    if not chosen:
        if notify:
            StudentNotification.objects.create(
                student=student, kind='ASSIGNED',
                message=(f'No supervisor is available in {school.name} yet. '
                         'You will be assigned one automatically as soon as one is added.'))
        return []
    StudentSupervisor.objects.bulk_create(
        [StudentSupervisor(student=student, supervisor=s) for s in chosen])
    if notify:
        _notify(student, chosen, school)
    return chosen


def _notify(student, supervisors, school):
    when = when_text()
    who = f'{student.user.full_name} ({student.user.reg_no})'
    for sup in supervisors:
        n_students = StudentSupervisor.objects.filter(supervisor=sup).count()
        groups = supervision_counts(sup)['group_projects']
        Notification.objects.create(
            supervisor=sup, project=None,
            message=(f'On {when}, {who} was assigned to you. You now supervise {n_students} '
                     f'student(s) and {groups} group(s). Please announce to them and set a meeting time.')[:255])
    names = ' and '.join(s.user.full_name for s in supervisors)
    StudentNotification.objects.create(
        student=student, kind='ASSIGNED',
        message=(f'On {when} you were assigned to {names} ({school.name}). '
                 'They will supervise your project. Watch the Announcements tab for the meeting time.')[:600])


def assign_waiting(school):
    """A new supervisor appeared: give students of this school who still have nobody."""
    waiting = (Student.objects.filter(programme__department__school=school)
               .exclude(supervisor_links__isnull=False)
               .select_related('user', 'programme__department__school').order_by('student_id'))
    for st in waiting:
        assign_student(st)


def backfill():
    """Run once for students who registered before this feature existed.
    A student already in a project keeps that project's supervisors (nobody is notified)."""
    done = 0
    for st in Student.objects.select_related('user', 'programme__department__school').order_by('student_id'):
        if StudentSupervisor.objects.filter(student=st).exists():
            continue
        member = ProjectMember.objects.filter(student=st).select_related('project').first()
        if member:
            sups = list(Supervisor.objects.filter(project_supervisors__project=member.project))
            StudentSupervisor.objects.bulk_create(
                [StudentSupervisor(student=st, supervisor=s) for s in sups])
            done += 1 if sups else 0
        else:
            done += 1 if assign_student(st) else 0
    return done


# ---------------- used when a project is submitted ----------------
def project_supervisors_for(leader, chosen_ids):
    """The project gets the leader's assigned supervisors (the student does not choose)."""
    sups = list(Supervisor.objects.filter(student_links__student=leader).order_by('supervisor_id'))
    if not sups and chosen_ids:
        sups = list(Supervisor.objects.filter(pk__in=chosen_ids)[:PER_STUDENT])
    if not sups:
        raise serializers.ValidationError(
            'No supervisor is assigned to you yet. Please ask the admin to add a supervisor for your school.')
    return sups[:PER_STUDENT]


def sync_member_supervisors(project, supervisors):
    """Everybody in the project has the project's supervisors, nobody else."""
    keep = {s.pk for s in supervisors}
    for m in ProjectMember.objects.filter(project=project):
        StudentSupervisor.objects.filter(student_id=m.student_id).exclude(supervisor_id__in=keep).delete()
        have = set(StudentSupervisor.objects.filter(student_id=m.student_id)
                   .values_list('supervisor_id', flat=True))
        StudentSupervisor.objects.bulk_create(
            [StudentSupervisor(student_id=m.student_id, supervisor_id=s) for s in keep - have])