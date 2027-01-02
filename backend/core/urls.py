from django.urls import include, path
from rest_framework.routers import SimpleRouter
from rest_framework_simplejwt.views import TokenRefreshView

from .announcements import (
    AnnouncementDetailView, AnnouncementFileView, AnnouncementListCreateView,
    AnnouncementReadView, AnnouncementTargetsView, MySupervisorsView,
    StudentNotificationListView, StudentNotificationReadAllView,
)
from .views import (
    CourseListView, DocumentDeleteView, DocumentFileView, LoginView, MeView,
    MilestoneDetailView, MilestoneSubmissionsView, MostAccessedView, MyProjectView,
    NotificationListView, NotificationReadView, ProgrammeListView, ProjectDetailView,
    ProjectDocumentsView, ProjectListCreateView, ProjectMilestonesView,
    ProjectProgressView, QuickSearchView, RegisterView, SearchSuggestView, SubmissionAssessmentsView,
    StructureView, SubmissionDownloadView, SupervisedProjectsView, SupervisorListView,
    TechnologyViewSet,
)

router = SimpleRouter()
router.register('technologies', TechnologyViewSet, basename='technology')

urlpatterns = [
    path('auth/register/', RegisterView.as_view(), name='register'),
    path('auth/login/', LoginView.as_view(), name='login'),
    path('auth/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('auth/me/', MeView.as_view(), name='me'),
    path('programmes/', ProgrammeListView.as_view(), name='programmes'),
    path('courses/', CourseListView.as_view(), name='courses'),
    path('supervisors/', SupervisorListView.as_view(), name='supervisors'),
    path('projects/', ProjectListCreateView.as_view(), name='projects'),
    path('projects/mine/', MyProjectView.as_view(), name='my-project'),
    path('projects/supervised/', SupervisedProjectsView.as_view(), name='supervised-projects'),
    path('projects/<int:pk>/', ProjectDetailView.as_view(), name='project-detail'),
    path('projects/<int:pk>/documents/', ProjectDocumentsView.as_view(), name='project-documents'),
    path('projects/<int:pk>/milestones/', ProjectMilestonesView.as_view(), name='project-milestones'),
    path('projects/<int:pk>/progress/', ProjectProgressView.as_view(), name='project-progress'),
    path('milestones/<int:pk>/', MilestoneDetailView.as_view(), name='milestone-detail'),
    path('milestones/<int:pk>/submissions/', MilestoneSubmissionsView.as_view(), name='milestone-submissions'),
    path('submissions/<int:pk>/download/', SubmissionDownloadView.as_view(), name='submission-download'),
    path('submissions/<int:pk>/assessments/', SubmissionAssessmentsView.as_view(), name='submission-assessments'),
    path('documents/<int:pk>/', DocumentDeleteView.as_view(), name='document-delete'),
    path('documents/<int:pk>/view/', DocumentFileView.as_view(action='VIEW'), name='document-view'),
    path('documents/<int:pk>/download/', DocumentFileView.as_view(action='DOWNLOAD'), name='document-download'),
    path('reports/most-accessed/', MostAccessedView.as_view(), name='most-accessed'),
    path('structure/', StructureView.as_view(), name='structure'),
    path('search/quick/', QuickSearchView.as_view(), name='search-quick'),
    path('search/suggest/', SearchSuggestView.as_view(), name='search-suggest'),
    path('announcements/', AnnouncementListCreateView.as_view(), name='announcements'),
    path('announcements/targets/', AnnouncementTargetsView.as_view(), name='announcement-targets'),
    path('announcements/<int:pk>/', AnnouncementDetailView.as_view(), name='announcement-detail'),
    path('announcements/<int:pk>/file/', AnnouncementFileView.as_view(), name='announcement-file'),
    path('announcements/<int:pk>/read/', AnnouncementReadView.as_view(), name='announcement-read'),
    path('my-supervisors/', MySupervisorsView.as_view(), name='my-supervisors'),
    path('student/notifications/', StudentNotificationListView.as_view(), name='student-notifications'),
    path('student/notifications/read-all/', StudentNotificationReadAllView.as_view(), name='student-notifications-read'),
    path('notifications/', NotificationListView.as_view(), name='notifications'),
    path('notifications/<int:pk>/read/', NotificationReadView.as_view(), name='notification-read'),
    path('', include(router.urls)),
]