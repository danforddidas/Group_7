import django_filters

from .models import Project


class ProjectFilter(django_filters.FilterSet):
    # /api/projects/?technology=Django   (name contains, any case)
    technology = django_filters.CharFilter(
        field_name='project_technologies__technology__name',
        lookup_expr='icontains', distinct=True)
    # /api/projects/?supervisor=2   (supervisor_id)
    supervisor = django_filters.NumberFilter(
        field_name='project_supervisors__supervisor__supervisor_id', distinct=True)

    class Meta:
        model = Project
        fields = ['programme', 'academic_year', 'status', 'is_group',
                  'technology', 'supervisor']