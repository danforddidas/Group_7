from django.urls import include, path
from rest_framework.routers import SimpleRouter
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    CourseListView, LoginView, MeView, MyProjectView, NotificationListView,
    NotificationReadView, ProgrammeListView, ProjectDetailView,
    ProjectListCreateView, RegisterView, SupervisorListView, TechnologyViewSet,QuickSearchView,StructureView,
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
    path('projects/<int:pk>/', ProjectDetailView.as_view(), name='project-detail'),
    path('notifications/', NotificationListView.as_view(), name='notifications'),
    path('notifications/<int:pk>/read/', NotificationReadView.as_view(), name='notification-read'),
    path('', include(router.urls)),
        path('structure/', StructureView.as_view(), name='structure'),
        path('search/quick/', QuickSearchView.as_view(), name='search-quick'),
]