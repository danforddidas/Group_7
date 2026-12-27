from django.shortcuts import render
from django.db.models import Q
from rest_framework.throttling import AnonRateThrottle

from rest_framework import generics, status, viewsets
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from .filters import ProjectFilter
from .models import Course, Notification, Programme, Project, Supervisor, Technology,School
from .permissions import IsAdminOrReadOnly, IsStudent, IsStudentOrReadOnly, IsSupervisor
from .serializers import (
    CourseSerializer, LoginSerializer, NotificationSerializer,
    ProgrammeSerializer, ProjectCreateSerializer, ProjectDetailSerializer,
    ProjectListSerializer, RegisterSerializer, SupervisorBriefSerializer,
    TechnologySerializer, UserSerializer,
)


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
            .select_related('course')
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
    search_fields = ['title', 'area', 'course__title', 'course__code',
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
    permission_classes = [IsAuthenticated]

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
    permission_classes = [IsAuthenticated]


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
    
class QuickSearchThrottle(AnonRateThrottle):
    rate = '30/min'          # stops people hammering the public search


class QuickSearchView(APIView):
    """
    GET /api/search/quick/?q=hostel&by=issue        (no login needed)
    by = issue | technology | course
    Shows only safe facts about earlier projects: title, area, year, course, technologies.
    No student names, no supervisors, no files.
    """
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [QuickSearchThrottle]

    def get(self, request):
        q = request.query_params.get('q', '').strip()
        by = request.query_params.get('by', 'issue')
        if by not in ('issue', 'technology', 'course'):
            return Response({'detail': 'by must be issue, technology or course.'}, status=400)
        if len(q) < 2:
            return Response([])

        if by == 'technology':
            cond = Q(project_technologies__technology__name__icontains=q)
        elif by == 'course':
            cond = Q(course__title__icontains=q) | Q(course__code__icontains=q)
        else:
            cond = Q(title__icontains=q) | Q(area__icontains=q)

        projects = (Project.objects
                    .select_related('course')
                    .prefetch_related('project_technologies__technology')
                    .filter(cond).exclude(status='Rejected')
                    .distinct().order_by('-created_at', '-project_id')[:6])
        return Response([
            {
                'project_id': p.project_id,
                'title': p.title,
                'area': p.area,
                'academic_year': p.academic_year,
                'course': p.course.code,
                'technologies': [pt.technology.name for pt in p.project_technologies.all()],
            }
            for p in projects
        ])
        
class StructureView(APIView):
    """
    GET /api/structure/   school > department > programme > course, in one answer.
    The submit-project form uses it for the School > Department > Course drop-downs.
    """
    permission_classes = [IsAuthenticated]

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
# Create your views here.
