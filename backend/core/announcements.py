"""Announcements.

 * A supervisor writes one and sends it to the groups / individuals he supervises, and
   (optionally) to his assigned students who have no project yet.
 * The admin can send to any projects, to ALL supervisors, to ALL students, or to everyone.
 * Only the chosen people are notified.  An announcement can carry a file and a meeting time."""
import os
import uuid

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import transaction
from django.db.models import Q
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.utils.text import get_valid_filename
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .helpers import supervision_counts, when_text
from .models import (
    Announcement, AnnouncementRecipient, AnnouncementTarget, Notification, Project,
    ProjectMember, Student, StudentNotification, StudentSupervisor, Supervisor, User,
)
from .permissions import IsStudent
from .serializers import ALLOWED_EXTENSIONS, MAX_UPLOAD_MB


def _flag(request, name):
    return str(request.data.get(name, '')).lower() in ('1', 'true', 'yes', 'on')


def _author(ann):
    """Name of whoever wrote it: the supervisor, or the admin."""
    if ann.supervisor_id:
        return ann.supervisor.user.full_name
    return ann.admin.full_name if ann.admin_id else 'Admin'


def _is_author(user, ann):
    if user.role == 'supervisor':
        return bool(ann.supervisor_id) and ann.supervisor.user_id == user.pk
    return user.role == 'admin' and ann.admin_id == user.pk


def _all_projects():
    return Project.objects.prefetch_related('members').order_by('-is_group', 'group_no', 'title')


def _filename(ann):
    return os.path.basename(ann.file_path).split('_', 1)[-1] if ann.file_path else None


def _target_info(project):
    return {'project_id': project.project_id, 'title': project.title,
            'group_no': project.group_no, 'is_group': project.is_group,
            'member_count': len(project.members.all())}


def _supervised(supervisor):
    return (Project.objects.filter(project_supervisors__supervisor=supervisor)
            .prefetch_related('members').distinct().order_by('-is_group', 'group_no', 'title'))


def _waiting_students(supervisor):
    """Students assigned to this supervisor who have not joined a project yet."""
    return (Student.objects.filter(supervisor_links__supervisor=supervisor)
            .filter(membership__isnull=True).select_related('user').distinct())


def _item(ann):
    targets = [_target_info(t.project) for t in ann.targets.all()]
    groups = sum(1 for t in targets if t['is_group'])
    return {
        'announcement_id': ann.announcement_id, 'title': ann.title, 'message': ann.message,
        'filename': _filename(ann), 'created_at': ann.created_at, 'meeting_at': ann.meeting_at,
        'from': _author(ann), 'targets': targets,
        'sent': {
            'groups': groups, 'individuals': len(targets) - groups,
            'students': ann.student_notifications.filter(kind='ANNOUNCEMENT').count(),
            'supervisors': sum(1 for r in ann.recipients.all() if r.user.role == 'supervisor'),
        },
    }


def _parse_meeting(raw):
    raw = str(raw or '').strip()
    if not raw:
        return None, None
    when = parse_datetime(raw)
    if when is None:
        return None, 'The meeting time is not a valid date and time.'
    if timezone.is_naive(when):
        when = timezone.make_aware(when)
    return when, None


class AnnouncementTargetsView(APIView):
    """GET /api/announcements/targets/  who the user may send to."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        if user.role == 'supervisor':
            sup = user.supervisor
            return Response({
                'projects': [_target_info(p) for p in _supervised(sup)],
                'waiting_students': _waiting_students(sup).count(),
                'all_students': None, 'all_supervisors': None,
            })
        if user.role == 'admin':
            return Response({
                'projects': [_target_info(p) for p in _all_projects()],
                'waiting_students': 0,
                'all_students': Student.objects.count(),
                'all_supervisors': Supervisor.objects.count(),
            })
        return Response({'detail': 'Only supervisors and admins can send announcements.'},
                        status=status.HTTP_403_FORBIDDEN)


class AnnouncementListCreateView(APIView):
    """
    GET  /api/announcements/   supervisor: the ones he sent + the ones the admin sent him
                               student:    the ones sent to HIM (his project, or him directly)
                               admin:      all of them
    POST /api/announcements/   supervisor or admin sends one
         form-data: title, message, project_ids (repeated), file, meeting_at,
                    to_waiting (supervisor), to_supervisors / to_students (admin)
    """
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get(self, request):
        user = request.user
        rel = ('supervisor__user', 'admin')
        pre = ('targets__project__members', 'recipients__user')
        if user.role == 'supervisor':
            supervisor = user.supervisor
            mine = (Announcement.objects.filter(supervisor=supervisor)
                    .select_related(*rel).prefetch_related(*pre).order_by('-created_at'))
            got = (Announcement.objects.filter(recipients__user=user)
                   .select_related(*rel).prefetch_related(*pre).order_by('-created_at'))
            return Response({
                'role': 'supervisor',
                'summary': {**supervision_counts(supervisor),
                            'assigned_students': StudentSupervisor.objects.filter(
                                supervisor=supervisor).count()},
                'announcements': [_item(a) for a in mine],
                'received': [_item(a) for a in got],
            })
        if user.role == 'student':
            student = user.student
            membership = (ProjectMember.objects.select_related('project')
                          .filter(student=student).first())
            project = membership.project if membership else None
            unread_ids = set(StudentNotification.objects.filter(
                student=student, kind='ANNOUNCEMENT', is_read=False
            ).values_list('announcement_id', flat=True))
            cond = Q(recipients__user=user)
            if project:
                cond |= Q(targets__project=project)
            items = (Announcement.objects.filter(cond).distinct()
                     .select_related(*rel).order_by('-created_at'))
            return Response({
                'role': 'student',
                'project': ({'project_id': project.project_id, 'title': project.title,
                             'group_no': project.group_no, 'is_group': project.is_group}
                            if project else None),
                'unread': len(unread_ids),
                'announcements': [{
                    'announcement_id': a.announcement_id, 'title': a.title, 'message': a.message,
                    'filename': _filename(a), 'created_at': a.created_at,
                    'meeting_at': a.meeting_at, 'from': _author(a),
                    'is_read': a.announcement_id not in unread_ids,
                } for a in items],
            })
        if user.role == 'admin':
            items = (Announcement.objects.select_related(*rel).prefetch_related(*pre)
                     .order_by('-created_at'))
            return Response({'role': 'admin', 'announcements': [_item(a) for a in items]})
        return Response({'role': user.role, 'announcements': []})

    def post(self, request):
        user = request.user
        if user.role not in ('supervisor', 'admin'):
            return Response({'detail': 'Only supervisors and admins can send announcements.'},
                            status=status.HTTP_403_FORBIDDEN)
        is_admin = user.role == 'admin'
        supervisor = None if is_admin else user.supervisor

        to_supervisors = _flag(request, 'to_supervisors')
        to_students = _flag(request, 'to_students')
        to_waiting = _flag(request, 'to_waiting')
        if (to_supervisors or to_students) and not is_admin:
            return Response({'detail': 'Only the admin can send to all supervisors or all students.'},
                            status=status.HTTP_403_FORBIDDEN)

        title = ' '.join(str(request.data.get('title', '')).split())
        message = str(request.data.get('message', '')).strip()
        if not title or len(title) > 200:
            return Response({'detail': 'Write a title (up to 200 characters).'}, status=400)
        if not message:
            return Response({'detail': 'Write the message.'}, status=400)
        meeting, bad = _parse_meeting(request.data.get('meeting_at'))
        if bad:
            return Response({'detail': bad}, status=400)

        raw = (request.data.getlist('project_ids') if hasattr(request.data, 'getlist')
               else request.data.get('project_ids', []))
        try:
            ids = sorted({int(x) for x in raw})
        except (TypeError, ValueError):
            return Response({'detail': 'project_ids must be numbers.'}, status=400)
        if not (ids or to_supervisors or to_students or to_waiting):
            return Response({'detail': 'Choose at least one group, individual or audience to receive it.'},
                            status=400)
        pool = _all_projects() if is_admin else _supervised(supervisor)
        projects = list(pool.filter(pk__in=ids))
        if len(projects) != len(ids):
            return Response({'detail': 'You can only send to projects you supervise.'},
                            status=status.HTTP_403_FORBIDDEN)

        upload = request.FILES.get('file')
        if upload:
            ext = os.path.splitext(upload.name)[1].lower()
            if ext not in ALLOWED_EXTENSIONS:
                return Response({'detail': f'File type {ext or "(none)"} is not allowed.'}, status=400)
            if upload.size > MAX_UPLOAD_MB * 1024 * 1024:
                return Response({'detail': f'The file is bigger than {MAX_UPLOAD_MB} MB.'}, status=400)

        storage = FileSystemStorage(location=settings.MEDIA_ROOT)
        saved = None
        if upload:
            safe = get_valid_filename(os.path.basename(upload.name))
            owner = supervisor.pk if supervisor else 'admin'
            saved = storage.save(f'announcements/{owner}/{uuid.uuid4().hex[:8]}_{safe}', upload)
        try:
            with transaction.atomic():
                ann = Announcement.objects.create(
                    supervisor=supervisor, admin=user if is_admin else None,
                    title=title, message=message, file_path=saved, meeting_at=meeting)
                AnnouncementTarget.objects.bulk_create(
                    [AnnouncementTarget(announcement=ann, project=p) for p in projects])

                # ---- students: members of the chosen projects + the chosen audiences ----
                student_project = {m.student_id: m.project_id for m in
                                   ProjectMember.objects.filter(project__in=projects)}
                direct = {}                                    # student_id -> user_id
                if to_students:
                    direct.update(Student.objects.values_list('student_id', 'user_id'))
                if to_waiting and supervisor:
                    direct.update(_waiting_students(supervisor).values_list('student_id', 'user_id'))
                for sid in direct:
                    if sid not in student_project:
                        student_project[sid] = (ProjectMember.objects.filter(student_id=sid)
                                                .values_list('project_id', flat=True).first())
                text = f'New announcement from {user.full_name}: {title}'
                if meeting:
                    text += f'. Meeting: {when_text(meeting)}'
                if saved:
                    text += ' (file attached)'
                StudentNotification.objects.bulk_create([
                    StudentNotification(student_id=sid, project_id=pid, announcement=ann,
                                        kind='ANNOUNCEMENT', message=text[:600])
                    for sid, pid in student_project.items()])
                if direct:
                    AnnouncementRecipient.objects.bulk_create(
                        [AnnouncementRecipient(announcement=ann, user_id=uid) for uid in direct.values()])

                # ---- supervisors ----
                if supervisor:
                    sent = _item(Announcement.objects.prefetch_related(
                        'targets__project__members', 'recipients__user').get(pk=ann.pk))['sent']
                    Notification.objects.create(
                        supervisor=supervisor, project=projects[0] if projects else None,
                        message=(f'Announcement "{title}" sent to {sent["groups"]} group(s) and '
                                 f'{sent["individuals"]} individual(s), {sent["students"]} student(s).')[:255])
                else:
                    told = set()
                    note = f'Admin {user.full_name} sent the announcement "{title}"'
                    if to_supervisors:
                        sups = list(Supervisor.objects.select_related('user'))
                        AnnouncementRecipient.objects.bulk_create(
                            [AnnouncementRecipient(announcement=ann, user_id=s.user_id) for s in sups])
                        for s in sups:
                            told.add(s.pk)
                            Notification.objects.create(supervisor=s, project=None,
                                                        message=(note + ' to all supervisors.')[:255])
                    for p in projects:
                        for ps in p.project_supervisors.all():
                            if ps.supervisor_id in told:
                                continue
                            told.add(ps.supervisor_id)
                            Notification.objects.create(
                                supervisor_id=ps.supervisor_id, project=p,
                                message=(note + ' to your project(s).')[:255])
        except Exception:
            if saved:
                storage.delete(saved)
            raise
        ann = (Announcement.objects.select_related('supervisor__user', 'admin')
               .prefetch_related('targets__project__members', 'recipients__user').get(pk=ann.pk))
        return Response(_item(ann), status=status.HTTP_201_CREATED)


class AnnouncementDetailView(APIView):
    """DELETE /api/announcements/5/   the one who wrote it (or an admin)"""
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        ann = get_object_or_404(Announcement, pk=pk)
        if not (request.user.role == 'admin' or _is_author(request.user, ann)):
            return Response({'detail': 'Only the author can delete it.'},
                            status=status.HTTP_403_FORBIDDEN)
        path = (settings.MEDIA_ROOT / ann.file_path).resolve() if ann.file_path else None
        ann.delete()            # MySQL removes its targets, recipients and student notifications
        if path and str(path).startswith(str(settings.MEDIA_ROOT.resolve())) and path.is_file():
            path.unlink()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AnnouncementFileView(APIView):
    """GET /api/announcements/5/file/   author, admin, or somebody it was sent to"""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        ann = get_object_or_404(Announcement, pk=pk)
        user = request.user
        allowed = (user.role == 'admin' or _is_author(user, ann)
                   or AnnouncementRecipient.objects.filter(announcement=ann, user=user).exists()
                   or (user.role == 'student' and ProjectMember.objects.filter(
                       student__user=user, project__announcement_targets__announcement=ann).exists()))
        if not allowed:
            return Response({'detail': 'This announcement was not sent to you.'},
                            status=status.HTTP_403_FORBIDDEN)
        if not ann.file_path:
            return Response({'detail': 'This announcement has no file.'}, status=404)
        full = (settings.MEDIA_ROOT / ann.file_path).resolve()
        if not str(full).startswith(str(settings.MEDIA_ROOT.resolve())) or not full.is_file():
            return Response({'detail': 'The file is not available on the server.'}, status=404)
        return FileResponse(open(full, 'rb'), as_attachment=True, filename=_filename(ann))


class AnnouncementReadView(APIView):
    """POST /api/announcements/5/read/   a student marks it as read"""
    permission_classes = [IsStudent]

    def post(self, request, pk):
        StudentNotification.objects.filter(
            student=request.user.student, announcement_id=pk).update(is_read=True)
        return Response({'detail': 'Marked as read.'})


# ---------------- student notifications ----------------
class StudentNotificationListView(APIView):
    """GET /api/student/notifications/   supervisor assigned, added to a group, announcements"""
    permission_classes = [IsStudent]

    def get(self, request):
        rows = (StudentNotification.objects.filter(student=request.user.student)
                .order_by('-created_at', '-notification_id')[:100])
        return Response([{
            'notification_id': n.notification_id, 'kind': n.kind, 'message': n.message,
            'is_read': n.is_read, 'created_at': n.created_at,
            'project_id': n.project_id, 'announcement_id': n.announcement_id,
        } for n in rows])


class StudentNotificationReadAllView(APIView):
    """POST /api/student/notifications/read-all/"""
    permission_classes = [IsStudent]

    def post(self, request):
        StudentNotification.objects.filter(
            student=request.user.student, is_read=False).update(is_read=True)
        return Response({'detail': 'All marked as read.'})


class MySupervisorsView(APIView):
    """GET /api/my-supervisors/   the supervisors assigned to the logged-in student"""
    permission_classes = [IsStudent]

    def get(self, request):
        rows = (StudentSupervisor.objects.filter(student=request.user.student)
                .select_related('supervisor__user', 'supervisor__department')
                .order_by('assigned_at', 'id'))
        return Response([{
            'supervisor_id': r.supervisor_id, 'full_name': r.supervisor.user.full_name,
            'email': r.supervisor.user.email, 'department': r.supervisor.department.name,
            'assigned_at': r.assigned_at,
        } for r in rows])