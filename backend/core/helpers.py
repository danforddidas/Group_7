"""Small shared helpers: number formats, group numbers, notification texts."""
import re
from datetime import date

from django.utils import timezone

from .models import Project, ProjectMember, StudentNotification

# Student registration number:  4564/T.2023
STUDENT_REG_RE = re.compile(r'^\d{4,5}/T\.20\d{2}$')
STUDENT_REG_HELP = 'Use the format 4564/T.2023 (number, then /T. and the year).'

# Staff number:  0001/2026   (4 digits, "/", the CURRENT year)
STAFF_NO_RE = re.compile(r'^(\d{4})/(\d{4})$')


def normalize_student_reg(value):
    return value.strip().upper()


def is_valid_student_reg(value):
    return bool(STUDENT_REG_RE.match(value))


def staff_no_help():
    return f'Use the format 0001/{date.today().year} (4 digits, a slash, then the current year).'


def is_valid_staff_no(value):
    m = STAFF_NO_RE.match(value)
    return bool(m) and int(m.group(2)) == date.today().year


def next_group_no(academic_year):
    """GRP-2026-0001, GRP-2026-0002 ... (one counter per starting year)."""
    prefix = f'GRP-{academic_year[:4]}-'
    biggest = 0
    for number in Project.objects.filter(group_no__startswith=prefix).values_list('group_no', flat=True):
        try:
            biggest = max(biggest, int(number.rsplit('-', 1)[1]))
        except ValueError:
            pass
    return f'{prefix}{biggest + 1:04d}'


def when_text(moment=None):
    return timezone.localtime(moment or timezone.now()).strftime('%d %b %Y, %H:%M')


def supervision_counts(supervisor):
    """How many individual projects, group projects and students a supervisor has."""
    mine = Project.objects.filter(project_supervisors__supervisor=supervisor).distinct()
    return {
        'individual_projects': mine.filter(is_group=False).count(),
        'group_projects': mine.filter(is_group=True).count(),
        'students': ProjectMember.objects.filter(
            project__project_supervisors__supervisor=supervisor).count(),
    }


def counts_text(counts):
    return (f"You now supervise {counts['individual_projects']} individual and "
            f"{counts['group_projects']} group project(s), {counts['students']} student(s) in total.")


def notify_group_members(project, leader, members, supervisors):
    """Tell every student of a new GROUP who added them, when, which group, who is in it
    and who supervises it. The leader gets a confirmation too."""
    if not project.is_group:
        return
    supervisor_names = ', '.join(s.user.full_name for s in supervisors) or 'not assigned yet'
    member_names = ', '.join([f'{leader.user.full_name} (leader)'] + [m.user.full_name for m in members])
    when = when_text()
    head = f'group {project.group_no} "{project.title}"'
    tail = f' Members: {member_names}. Supervisors: {supervisor_names}.'
    rows = [StudentNotification(
        student=leader, project=project, kind='ADDED',
        message=f'You created {head} on {when}.{tail}'[:600])]
    for m in members:
        rows.append(StudentNotification(
            student=m, project=project, kind='ADDED',
            message=f'{leader.user.full_name} added you to {head} on {when}.{tail}'[:600]))
    StudentNotification.objects.bulk_create(rows)