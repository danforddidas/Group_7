import os
import uuid
from datetime import timedelta

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import transaction
from django.db.models import Count, Q
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.text import get_valid_filename
from rest_framework import generics, status, viewsets
from rest_framework.pagination import PageNumberPagination
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from .filters import ProjectFilter
from .models import (
    AccessLog, Assessment, Course, Document, Milestone, Notification, Programme,
    Project, ProjectMember, School, Submission, Supervisor, Technology,
)
from .permissions import IsAdminOrReadOnly, IsStudent, IsStudentOrReadOnly, IsSupervisor
from .serializers import (
    AssessmentSerializer, CourseSerializer, DocumentSerializer, DocumentUploadSerializer,
    LoginSerializer, MilestoneSerializer, NotificationSerializer, ProgrammeSerializer,
    ProjectCreateSerializer, ProjectDetailSerializer, ProjectListSerializer,
    RegisterSerializer, SubmissionSerializer, SubmissionUploadSerializer,
    SupervisorBriefSerializer, TechnologySerializer, UserSerializer,
)


# =====================================================================
#  ACCOUNTS
# =====================================================================
class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            {
                'message': 'Registration successful. You can now log in.',
                'user': UserSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(TokenObtainPairView):
    serializer_class = LoginSerializer


class MeView(APIView):
    """Returns the logged-in user (needs the token)."""

    def get(self, request):
        return Response(UserSerializer(request.user).data)


class ProgrammeListView(generics.ListAPIView):
    queryset = Programme.objects.select_related('department').order_by('name')
    serializer_class = ProgrammeSerializer
    permission_classes = [AllowAny]


class CourseListView(generics.ListAPIView):
    queryset = Course.objects.order_by('code')
    serializer_class = CourseSerializer
    permission_classes = [AllowAny]
    filterset_fields = ['programme']


class TechnologyViewSet(viewsets.ModelViewSet):
    """GET list/one, POST add, PUT/PATCH change, DELETE remove."""
    queryset = Technology.objects.order_by('name')
    serializer_class = TechnologySerializer
    permission_classes = [IsAdminOrReadOnly]


# =====================================================================
#  PROJECTS
# =====================================================================
def project_queryset():
    """All projects with their related rows loaded in a few queries (fast)."""
    return (Project.objects
            .select_related('programme')
            .prefetch_related('members__student__user',
                              'project_technologies__technology',
                              'project_supervisors__supervisor__user',
                              'project_supervisors__supervisor__department')
            .order_by('-created_at', '-project_id'))


class ProjectPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size'   # /api/projects/?page_size=20
    max_page_size = 50


class ProjectListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/projects/?search=iot&technology=Django&academic_year=2025/2026   (F1 search)
    POST /api/projects/   a student submits a project (F2)
    """
    permission_classes = [IsStudentOrReadOnly]
    pagination_class = ProjectPagination
    filterset_class = ProjectFilter
    search_fields = ['title', 'area', 'programme__name',
                     'project_technologies__technology__name',
                     'project_supervisors__supervisor__user__first_name',
                     'project_supervisors__supervisor__user__last_name']

    def get_queryset(self):
        return project_queryset()

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return ProjectCreateSerializer
        return ProjectListSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        project = serializer.save()
        data = ProjectDetailSerializer(project_queryset().get(pk=project.pk)).data
        return Response(data, status=status.HTTP_201_CREATED)


class ProjectDetailView(generics.RetrieveAPIView):
    """GET /api/projects/5/  full details with members and supervisor contacts."""
    serializer_class = ProjectDetailSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        return project_queryset()


class MyProjectView(APIView):
    """GET /api/projects/mine/  the logged-in student's own project."""
    permission_classes = [IsStudent]

    def get(self, request):
        project = (project_queryset()
                   .filter(members__student__user=request.user).first())
        if project is None:
            return Response({'detail': 'You have not submitted or joined a project yet.'},
                            status=status.HTTP_404_NOT_FOUND)
        return Response(ProjectDetailSerializer(project).data)


class SupervisorListView(generics.ListAPIView):
    """GET /api/supervisors/  used by the submission form."""
    queryset = (Supervisor.objects.select_related('user', 'department')
                .order_by('user__first_name', 'user__last_name'))
    serializer_class = SupervisorBriefSerializer
    permission_classes = [AllowAny]


# ---------- Supervisor notifications ----------
class NotificationListView(generics.ListAPIView):
    """GET /api/notifications/   (?unread=1 for unread only)"""
    serializer_class = NotificationSerializer
    permission_classes = [IsSupervisor]

    def get_queryset(self):
        qs = (Notification.objects
              .filter(supervisor__user=self.request.user)
              .select_related('project').order_by('-created_at'))
        if self.request.query_params.get('unread') == '1':
            qs = qs.filter(is_read=False)
        return qs


class NotificationReadView(APIView):
    """POST /api/notifications/3/read/"""
    permission_classes = [IsSupervisor]

    def post(self, request, pk):
        updated = Notification.objects.filter(
            pk=pk, supervisor__user=request.user).update(is_read=True)
        if not updated:
            return Response({'detail': 'Notification not found.'},
                            status=status.HTTP_404_NOT_FOUND)
        return Response({'detail': 'Marked as read.'})


class AnnouncementView(APIView):
    """Project-scoped announcements, visible only to that project's members/supervisors."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role == 'student' and hasattr(request.user, 'student'):
            project_ids = ProjectMember.objects.filter(
                student=request.user.student
            ).values_list('project_id', flat=True)
            qs = Notification.objects.filter(
                project_id__in=project_ids
            )
        elif request.user.role == 'supervisor' and hasattr(request.user, 'supervisor'):
            qs = Notification.objects.filter(
                supervisor=request.user.supervisor
            )
        elif request.user.role == 'admin':
            qs = Notification.objects.all()
        else:
            qs = Notification.objects.none()

        qs = qs.filter(
            Q(message__startswith='[Announcement]') |
            Q(message__startswith='[StudentNotice]')
        ).select_related('project').order_by('-created_at', '-notification_id')

        data = [{
            'announcement_id': n.notification_id,
            'project_id': n.project_id,
            'project_title': n.project.title,
            'message': n.message,
            'is_read': n.is_read,
            'created_at': n.created_at,
        } for n in qs]
        return Response(data)

    def post(self, request):
        if request.user.role not in ('supervisor', 'admin'):
            return Response(
                {'detail': 'Only supervisors and admins can publish announcements.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        project_id = request.data.get('project')
        title = str(request.data.get('title', '')).strip()
        message = str(request.data.get('message', '')).strip()
        if not project_id:
            return Response({'project': ['This field is required.']}, status=status.HTTP_400_BAD_REQUEST)
        if not title or not message:
            return Response(
                {'detail': 'Both announcement title and message are required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        project = get_object_or_404(Project, pk=project_id)
        links = project.project_supervisors.select_related('supervisor')
        if request.user.role == 'supervisor':
            allowed = any(
                link.supervisor.user_id == request.user.user_id for link in links
            )
            if not allowed:
                return Response(
                    {'detail': 'You do not supervise this project.'},
                    status=status.HTTP_403_FORBIDDEN,
                )

        created = []
        for link in links:
            created.append(Notification.objects.create(
                supervisor=link.supervisor,
                project=project,
                message=f'[Announcement] {title}: {message}',
            ))
        if not created:
            return Response(
                {'detail': 'This project has no supervisors to receive the announcement.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({'detail': 'Announcement published to the project members and supervisors.'},
                        status=status.HTTP_201_CREATED)


# =====================================================================
#  DOCUMENTS and ACCESS LOG (F3)
# =====================================================================
def can_manage_project(user, project):
    """Admins and members of the project may upload or remove its documents."""
    if user.role == 'admin':
        return True
    return ProjectMember.objects.filter(project=project, student__user=user).exists()


def documents_queryset():
    return Document.objects.annotate(
        views=Count('access_logs', filter=Q(access_logs__action='VIEW')),
        downloads=Count('access_logs', filter=Q(access_logs__action='DOWNLOAD')),
    ).order_by('title')


class ProjectDocumentsView(APIView):
    """
    GET  /api/projects/5/documents/   list the documents of a project
    POST /api/projects/5/documents/   upload one (form-data: title, file)
    """
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        project = get_object_or_404(Project, pk=pk)
        docs = documents_queryset().filter(project=project)
        return Response(DocumentSerializer(docs, many=True).data)

    def post(self, request, pk):
        project = get_object_or_404(Project, pk=pk)
        if not can_manage_project(request.user, project):
            return Response({'detail': 'Only members of this project can upload documents.'},
                            status=status.HTTP_403_FORBIDDEN)
        serializer = DocumentUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        upload = serializer.validated_data['file']

        storage = FileSystemStorage(location=settings.MEDIA_ROOT)
        safe_name = get_valid_filename(os.path.basename(upload.name))
        saved_path = storage.save(f'documents/{project.pk}/{uuid.uuid4().hex[:8]}_{safe_name}', upload)
        try:
            doc = Document.objects.create(
                project=project, title=serializer.validated_data['title'], file_path=saved_path)
        except Exception:
            storage.delete(saved_path)          # do not leave a file without a database row
            raise
        return Response(DocumentSerializer(documents_queryset().get(pk=doc.pk)).data,
                        status=status.HTTP_201_CREATED)


class DocumentFileView(APIView):
    """
    GET /api/documents/3/view/       open in the browser   (logged as VIEW)
    GET /api/documents/3/download/   save to the computer  (logged as DOWNLOAD)
    """
    permission_classes = [IsAuthenticated]
    action = 'VIEW'

    def get(self, request, pk):
        doc = get_object_or_404(Document, pk=pk)
        full_path = (settings.MEDIA_ROOT / doc.file_path).resolve()
        # the path comes from the database, so make sure it stays inside the media folder
        if not str(full_path).startswith(str(settings.MEDIA_ROOT.resolve())) or not full_path.is_file():
            return Response({'detail': 'The file is not available on the server.'},
                            status=status.HTTP_404_NOT_FOUND)
        AccessLog.objects.create(document=doc, user=request.user, action=self.action)
        return FileResponse(open(full_path, 'rb'),
                            as_attachment=(self.action == 'DOWNLOAD'),
                            filename=full_path.name.split('_', 1)[-1])


class DocumentDeleteView(APIView):
    """DELETE /api/documents/3/   (project members and admins)"""
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        doc = get_object_or_404(Document, pk=pk)
        if not can_manage_project(request.user, doc.project):
            return Response({'detail': 'Only members of this project can remove documents.'},
                            status=status.HTTP_403_FORBIDDEN)
        full_path = (settings.MEDIA_ROOT / doc.file_path).resolve()
        doc.delete()                    # MySQL also removes its access_log rows
        if str(full_path).startswith(str(settings.MEDIA_ROOT.resolve())) and full_path.is_file():
            full_path.unlink()
        return Response(status=status.HTTP_204_NO_CONTENT)


class MostAccessedView(APIView):
    """
    GET /api/reports/most-accessed/
        ?by=document|project        (default document)
        &action=VIEW|DOWNLOAD       (default: both)
        &days=30                    (default: all time)
        &limit=10                   (default 10, max 50)
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        params = request.query_params
        by = params.get('by', 'document')
        if by not in ('document', 'project'):
            return Response({'detail': "by must be 'document' or 'project'."}, status=400)

        logs = AccessLog.objects.all()
        action = params.get('action', '').upper()
        if action:
            if action not in ('VIEW', 'DOWNLOAD'):
                return Response({'detail': "action must be 'VIEW' or 'DOWNLOAD'."}, status=400)
            logs = logs.filter(action=action)
        try:
            days = int(params.get('days', 0))
            limit = min(max(int(params.get('limit', 10)), 1), 50)
        except ValueError:
            return Response({'detail': 'days and limit must be numbers.'}, status=400)
        if days > 0:
            logs = logs.filter(accessed_at__gte=timezone.now() - timedelta(days=days))

        if by == 'document':
            rows = (logs.values('document_id', 'document__title',
                                'document__project_id', 'document__project__title')
                    .annotate(total=Count('log_id'))
                    .order_by('-total', 'document__title')[:limit])
            data = [{'document_id': r['document_id'], 'title': r['document__title'],
                     'project_id': r['document__project_id'],
                     'project_title': r['document__project__title'],
                     'total': r['total']} for r in rows]
        else:
            rows = (logs.values('document__project_id', 'document__project__title')
                    .annotate(total=Count('log_id'),
                              documents=Count('document_id', distinct=True))
                    .order_by('-total', 'document__project__title')[:limit])
            data = [{'project_id': r['document__project_id'],
                     'title': r['document__project__title'],
                     'documents': r['documents'], 'total': r['total']} for r in rows]
        return Response({'by': by, 'action': action or 'ALL', 'days': days or 'all', 'results': data})


# =====================================================================
#  SEARCH SUGGESTIONS (the drop-down under the search bar)
# =====================================================================
class SearchSuggestView(APIView):
    """GET /api/search/suggest/?q=sma  ->  up to 8 suggestions, best matches first."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        q = request.query_params.get('q', '').strip()
        if len(q) < 2:
            return Response([])

        found = []        # (rank, text, kind)

        def add(values, kind):
            for text in values:
                rank = 0 if text.lower().startswith(q.lower()) else 1
                found.append((rank, text, kind))

        add(Project.objects.filter(title__icontains=q).values_list('title', flat=True)[:10], 'project')
        add(Technology.objects.filter(name__icontains=q).values_list('name', flat=True)[:10], 'technology')
        add(Project.objects.filter(area__icontains=q).values_list('area', flat=True).distinct()[:10], 'area')

        seen, result = set(), []
        for rank, text, kind in sorted(found, key=lambda x: (x[0], len(x[1]), x[1].lower())):
            key = text.lower()
            if key in seen:
                continue
            seen.add(key)
            result.append({'text': text, 'type': kind})
            if len(result) == 8:
                break
        return Response(result)


# =====================================================================
#  MILESTONES, SUBMISSIONS, ASSESSMENT (F2)
# =====================================================================
def is_member(user, project):
    return ProjectMember.objects.filter(project=project, student__user=user).exists()


def is_project_supervisor(user, project):
    return project.project_supervisors.filter(supervisor__user=user).exists()


def can_see_project_work(user, project):
    """Who may see milestones, submissions and marks of a project."""
    return (user.role == 'admin' or is_member(user, project)
            or is_project_supervisor(user, project))


def deny(message):
    return Response({'detail': message}, status=status.HTTP_403_FORBIDDEN)


class ProjectMilestonesView(APIView):
    """
    GET  /api/projects/5/milestones/   list (members, supervisors of the project, admin)
    POST /api/projects/5/milestones/   add  (supervisors of the project, admin)
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        project = get_object_or_404(Project, pk=pk)
        if not can_see_project_work(request.user, project):
            return deny('You are not part of this project.')
        qs = project.milestones.order_by('due_date', 'milestone_id')
        return Response(MilestoneSerializer(qs, many=True).data)

    def post(self, request, pk):
        project = get_object_or_404(Project, pk=pk)
        if not (request.user.role == 'admin' or is_project_supervisor(request.user, project)):
            return deny('Only a supervisor of this project can add milestones.')
        serializer = MilestoneSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        milestone = serializer.save(project=project)
        return Response(MilestoneSerializer(milestone).data, status=status.HTTP_201_CREATED)


class MilestoneDetailView(APIView):
    """PATCH or DELETE /api/milestones/3/   (supervisors of the project, admin)"""
    permission_classes = [IsAuthenticated]

    def _load(self, request, pk):
        milestone = get_object_or_404(Milestone.objects.select_related('project'), pk=pk)
        allowed = (request.user.role == 'admin'
                   or is_project_supervisor(request.user, milestone.project))
        return milestone, allowed

    def patch(self, request, pk):
        milestone, allowed = self._load(request, pk)
        if not allowed:
            return deny('Only a supervisor of this project can change milestones.')
        serializer = MilestoneSerializer(milestone, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, pk):
        milestone, allowed = self._load(request, pk)
        if not allowed:
            return deny('Only a supervisor of this project can delete milestones.')
        milestone.delete()          # MySQL also removes its submissions and marks
        return Response(status=status.HTTP_204_NO_CONTENT)


class MilestoneSubmissionsView(APIView):
    """
    GET  /api/milestones/3/submissions/   list
    POST /api/milestones/3/submissions/   a project member uploads work (form-data: file)
    """
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        milestone = get_object_or_404(Milestone.objects.select_related('project'), pk=pk)
        if not can_see_project_work(request.user, milestone.project):
            return deny('You are not part of this project.')
        qs = (milestone.submissions.select_related('milestone')
              .prefetch_related('assessments__assessor__user').order_by('-submitted_at'))
        return Response(SubmissionSerializer(qs, many=True).data)

    def post(self, request, pk):
        milestone = get_object_or_404(Milestone.objects.select_related('project'), pk=pk)
        project = milestone.project
        if not is_member(request.user, project):
            return deny('Only members of this project can submit work.')
        serializer = SubmissionUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        upload = serializer.validated_data['file']

        storage = FileSystemStorage(location=settings.MEDIA_ROOT)
        safe_name = get_valid_filename(os.path.basename(upload.name))
        saved = storage.save(
            f'submissions/{project.pk}/{milestone.pk}/{uuid.uuid4().hex[:8]}_{safe_name}', upload)
        try:
            with transaction.atomic():
                submission = Submission.objects.create(milestone=milestone, file_path=saved)
                for link in project.project_supervisors.select_related('supervisor'):
                    Notification.objects.create(
                        supervisor=link.supervisor, project=project,
                        message=f'New submission for "{milestone.title}" in {project.title}.')
        except Exception:
            storage.delete(saved)
            raise
        data = SubmissionSerializer(
            Submission.objects.select_related('milestone').get(pk=submission.pk)).data
        return Response(data, status=status.HTTP_201_CREATED)


class SubmissionDownloadView(APIView):
    """GET /api/submissions/7/download/   (members, supervisors of the project, admin)"""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        sub = get_object_or_404(Submission.objects.select_related('milestone__project'), pk=pk)
        if not can_see_project_work(request.user, sub.milestone.project):
            return deny('You are not part of this project.')
        full_path = (settings.MEDIA_ROOT / sub.file_path).resolve()
        if not str(full_path).startswith(str(settings.MEDIA_ROOT.resolve())) or not full_path.is_file():
            return Response({'detail': 'The file is not available on the server.'},
                            status=status.HTTP_404_NOT_FOUND)
        return FileResponse(open(full_path, 'rb'), as_attachment=True,
                            filename=full_path.name.split('_', 1)[-1])


class SubmissionAssessmentsView(APIView):
    """
    GET  /api/submissions/7/assessments/   see the marks (members, supervisors, admin)
    POST /api/submissions/7/assessments/   give marks (a supervisor of the project)
         body: {"marks": 85, "feedback": "Good work"}
         A supervisor who already marked it changes the mark instead of adding a second one.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        sub = get_object_or_404(Submission.objects.select_related('milestone__project'), pk=pk)
        if not can_see_project_work(request.user, sub.milestone.project):
            return deny('You are not part of this project.')
        qs = sub.assessments.select_related('assessor__user').order_by('-assessed_at')
        return Response(AssessmentSerializer(qs, many=True).data)

    def post(self, request, pk):
        sub = get_object_or_404(Submission.objects.select_related('milestone__project'), pk=pk)
        if request.user.role != 'supervisor' or not is_project_supervisor(
                request.user, sub.milestone.project):
            return deny('Only a supervisor of this project can give marks.')
        supervisor = request.user.supervisor
        existing = Assessment.objects.filter(submission=sub, assessor=supervisor).first()
        serializer = AssessmentSerializer(existing, data=request.data)
        serializer.is_valid(raise_exception=True)
        if existing:
            assessment = serializer.save(assessed_at=timezone.now())
            code = status.HTTP_200_OK
        else:
            assessment = serializer.save(submission=sub, assessor=supervisor)
            code = status.HTTP_201_CREATED
        return Response(AssessmentSerializer(assessment).data, status=code)


class ProjectProgressView(APIView):
    """
    GET /api/projects/5/progress/   the tracking page (F2)
    For every milestone: status, late or not, latest submission and the marks.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        project = get_object_or_404(Project, pk=pk)
        if not can_see_project_work(request.user, project):
            return deny('You are not part of this project.')
        today = timezone.localdate()
        rows, all_marks, submitted, assessed = [], [], 0, 0
        milestones = project.milestones.order_by('due_date', 'milestone_id')
        for m in milestones:
            subs = list(m.submissions.select_related('milestone')
                        .prefetch_related('assessments__assessor__user')
                        .order_by('-submitted_at'))
            latest = subs[0] if subs else None
            marks = [a.marks for a in latest.assessments.all()] if latest else []
            if latest:
                submitted += 1
            if marks:
                assessed += 1
                all_marks.extend(marks)
            state = 'Assessed' if marks else 'Submitted' if latest else 'Not submitted'
            rows.append({
                'milestone_id': m.milestone_id,
                'title': m.title,
                'due_date': m.due_date,
                'status': state,
                'overdue': (latest is None and m.due_date < today),
                'submissions': len(subs),
                'latest_submission': SubmissionSerializer(latest).data if latest else None,
                'average_marks': round(sum(marks) / len(marks), 1) if marks else None,
            })
        return Response({
            'project_id': project.pk,
            'title': project.title,
            'summary': {
                'milestones': len(rows),
                'submitted': submitted,
                'assessed': assessed,
                'overall_average': round(sum(all_marks) / len(all_marks), 1) if all_marks else None,
            },
            'milestones': rows,
        })


class SupervisedProjectsView(APIView):
    """GET /api/projects/supervised/   a supervisor's projects with work still to mark."""
    permission_classes = [IsSupervisor]

    def get(self, request):
        supervisor = request.user.supervisor
        projects = (Project.objects.filter(project_supervisors__supervisor=supervisor)
                    .order_by('title'))
        data = []
        for p in projects:
            pending = (Submission.objects.filter(milestone__project=p)
                       .exclude(assessments__assessor=supervisor).count())
            members = p.members.select_related('student__user').count()
            data.append({'project_id': p.pk, 'title': p.title, 'status': p.status,
                         'academic_year': p.academic_year, 'pending_to_mark': pending,
                         'is_group': p.is_group, 'member_count': members,
                         'group_number': (
                             f'GRP-{p.academic_year.split("/")[0]}-{p.project_id:04d}'
                             if p.is_group else None
                         )})
        return Response(data)


# =====================================================================
#  PUBLIC QUICK SEARCH and STRUCTURE
# =====================================================================
class QuickSearchThrottle(AnonRateThrottle):
    rate = '30/min'          # stops people hammering the public search


class QuickSearchView(APIView):
    """
    GET /api/search/quick/?q=hostel&by=issue        (no login needed)
    by = issue | technology | programme
    Shows only safe facts about earlier projects: title, area, year, programme, technologies.
    No student names, no supervisors, no files.
    """
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [QuickSearchThrottle]

    def get(self, request):
        q = request.query_params.get('q', '').strip()
        by = request.query_params.get('by', 'issue')
        if by not in ('issue', 'technology', 'programme'):
            return Response({'detail': 'by must be issue, technology or programme.'}, status=400)
        if len(q) < 2:
            return Response([])

        if by == 'technology':
            cond = Q(project_technologies__technology__name__icontains=q)
        elif by == 'programme':
            cond = Q(programme__name__icontains=q)
        else:
            cond = Q(title__icontains=q) | Q(area__icontains=q)

        projects = (Project.objects
                    .select_related('programme')
                    .prefetch_related('project_technologies__technology')
                    .filter(cond).exclude(status='Rejected')
                    .distinct().order_by('-created_at', '-project_id')[:6])
        return Response([
            {
                'project_id': p.project_id,
                'title': p.title,
                'area': p.area,
                'academic_year': p.academic_year,
                'programme': p.programme.name,
                'technologies': [pt.technology.name for pt in p.project_technologies.all()],
            }
            for p in projects
        ])


class StructureView(APIView):
    """
    GET /api/structure/   school > department > programme > course, in one answer.
    The submit-project form uses it for the School > Department > Course drop-downs.
    """
    permission_classes = [AllowAny]

    def get(self, request):
        schools = (School.objects
                   .prefetch_related('departments__programmes__courses')
                   .order_by('name'))
        data = []
        for sc in schools:
            departments = []
            for d in sorted(sc.departments.all(), key=lambda x: x.name):
                programmes = []
                for pr in sorted(d.programmes.all(), key=lambda x: x.name):
                    programmes.append({
                        'programme_id': pr.programme_id, 'name': pr.name,
                        'courses': [{'course_id': c.course_id, 'code': c.code, 'title': c.title}
                                    for c in sorted(pr.courses.all(), key=lambda x: x.code)],
                    })
                departments.append({'department_id': d.department_id, 'name': d.name,
                                    'programmes': programmes})
            data.append({'school_id': sc.school_id, 'name': sc.name, 'departments': departments})
        return Response(data)