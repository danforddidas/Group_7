from django.contrib import admin
import csv

from django import forms
from django.contrib import admin, messages
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.db import IntegrityError, OperationalError, transaction
from django.http import HttpResponse, HttpResponseRedirect

from .models import (
    AccessLog, Assessment, Course, Department, Document, Milestone,
    Notification, Programme, Project, ProjectMember, ProjectSupervisor,
    ProjectTechnology, School, Student, Submission, Supervisor, Technology, User,
)
from .helpers import (
    STUDENT_REG_HELP, is_valid_staff_no, is_valid_student_reg,
    normalize_student_reg, staff_no_help,
)

# ---------- Page titles ----------
admin.site.site_header = 'Student Project Repository - Administration'
admin.site.site_title = 'SPR Admin'
admin.site.index_title = 'Manage the repository'

# Django's own "Groups" page is not used, and bulk delete is switched off for safety
admin.site.unregister(Group)
admin.site.disable_action('delete_selected')

ROLES = [('student', 'student'), ('supervisor', 'supervisor'), ('admin', 'admin')]
STATUSES = [('Ongoing', 'Ongoing'), ('Approved', 'Approved'), ('Rejected', 'Rejected')]
ACTIONS = [('VIEW', 'VIEW'), ('DOWNLOAD', 'DOWNLOAD')]


# =====================================================================
#  Helpers
# =====================================================================
class SafeDBMixin:
    """Turns MySQL refusals (duplicate, still in use, trigger...) into a clear message
    instead of a crash page."""

    @staticmethod
    def _friendly(error):
        code = error.args[0] if error.args and isinstance(error.args[0], int) else None
        text = error.args[1] if len(error.args) > 1 else str(error)
        if code == 1062:
            return 'This record already exists (a value that must be unique is repeated).'
        if code == 1451:
            return 'Cannot delete: other records still depend on this one. Remove or change them first.'
        if code == 1452:
            return 'A selected related record does not exist.'
        if code in (3819, 4025):
            return 'A value is outside the allowed range.'
        if code == 1644:
            return text            # our trigger message, e.g. "A project can have only two supervisors"
        return None

    def _guard(self, request, call):
        try:
            return call()
        except (IntegrityError, OperationalError) as e:
            message = self._friendly(e)
            if message is None:
                raise
            self.message_user(request, message, messages.ERROR)
            return HttpResponseRedirect(request.get_full_path())

    def changeform_view(self, request, object_id=None, form_url='', extra_context=None):
        return self._guard(request, lambda: super(SafeDBMixin, self).changeform_view(
            request, object_id, form_url, extra_context))

    def delete_view(self, request, object_id, extra_context=None):
        def call():
            return super(SafeDBMixin, self).delete_view(request, object_id, extra_context)
        try:
            return call()
        except (IntegrityError, OperationalError) as e:
            message = self._friendly(e)
            if message is None:
                raise
            self.message_user(request, message, messages.ERROR)
            return HttpResponseRedirect(
                request.get_full_path().replace('/delete/', '/change/'))


def choice_field(choices, required=True):
    return forms.ChoiceField(choices=choices, required=required)


def export_as_csv(modeladmin, request, queryset):
    """Download the selected rows as a CSV file (opens in Excel)."""
    names = [f.name for f in modeladmin.model._meta.fields if f.name != 'password']
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename={modeladmin.model._meta.db_table}.csv'
    writer = csv.writer(response)
    writer.writerow(names)
    for obj in queryset:
        writer.writerow([getattr(obj, n) for n in names])
    return response


export_as_csv.short_description = 'Download selected as CSV'


# =====================================================================
#  Users
# =====================================================================
class UserAdminForm(forms.ModelForm):
    role = choice_field(ROLES)
    new_password = forms.CharField(
        required=False, widget=forms.PasswordInput,
        help_text='Leave empty to keep the current password.')

    class Meta:
        model = User
        fields = ['reg_no', 'first_name', 'last_name', 'email', 'role']

    def clean_new_password(self):
        pw = self.cleaned_data.get('new_password')
        if pw:
            validate_password(pw)
        return pw


@admin.register(User)
class UserAdmin(SafeDBMixin, admin.ModelAdmin):
    """Use the Students and Supervisors pages to add those people.
    Use this page to find any account, reset a password or create another admin."""
    form = UserAdminForm
    list_display = ('reg_no', 'first_name','last_name', 'email', 'role', 'created_at')
    list_filter = ('role',)
    search_fields = ('reg_no', 'first_name','last_name', 'email')
    actions = [export_as_csv]

    def save_model(self, request, obj, form, change):
        pw = form.cleaned_data.get('new_password')
        if pw:
            obj.set_password(pw)
        elif not change:
            obj.set_unusable_password()   # a new user without a password cannot log in
        super().save_model(request, obj, form, change)

    def has_delete_permission(self, request, obj=None):
        if obj is not None and obj.pk == request.user.pk:
            return False                  # an admin cannot delete their own account
        return super().has_delete_permission(request, obj)


# ---------- Students and supervisors: create the account and the profile together ----------
class PersonCreateForm(forms.ModelForm):
    reg_no = forms.CharField(max_length=30, label='Registration number')
    first_name = forms.CharField(max_length=100)
    last_name = forms.CharField(max_length=100)
    email = forms.EmailField(max_length=100)
    password = forms.CharField(widget=forms.PasswordInput)

    def clean_reg_no(self):
        value = self.cleaned_data['reg_no'].strip()
        if User.objects.filter(reg_no__iexact=value).exists():
            raise forms.ValidationError('This registration number is already registered.')
        return value

    def clean_email(self):
        value = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise forms.ValidationError('This email is already registered.')
        return value

    def clean_password(self):
        pw = self.cleaned_data['password']
        validate_password(pw)
        return pw


class StudentCreateForm(PersonCreateForm):
    field_order = ['reg_no', 'first_name','last_name', 'email', 'password', 'programme']

    class Meta:
        model = Student
        fields = ['programme']

    def clean_reg_no(self):
        value = normalize_student_reg(super().clean_reg_no())
        if not is_valid_student_reg(value):
            raise forms.ValidationError(STUDENT_REG_HELP)
        return value


class SupervisorCreateForm(PersonCreateForm):
    field_order = ['reg_no', 'first_name','last_name', 'email', 'password', 'department']

    class Meta:
        model = Supervisor
        fields = ['department']

    def clean_reg_no(self):
        value = super().clean_reg_no()
        if not is_valid_staff_no(value):
            raise forms.ValidationError(staff_no_help())
        return value


class PersonAdmin(SafeDBMixin, admin.ModelAdmin):
    role = None
    create_form = None

    def get_form(self, request, obj=None, **kwargs):
        if obj is None:
            kwargs['form'] = self.create_form
        return super().get_form(request, obj, **kwargs)

    def get_readonly_fields(self, request, obj=None):
        return ('user',) if obj else ()

    @admin.display(description='First name', ordering='user__first_name')
    def first_name(self, obj):
        return obj.user.first_name

    @admin.display(description='Last name', ordering='user__last_name')
    def last_name(self, obj):
        return obj.user.last_name

    def save_model(self, request, obj, form, change):
        if change:
            return super().save_model(request, obj, form, change)
        data = form.cleaned_data
        with transaction.atomic():
            obj.user = User.objects.create_user(
                reg_no=data['reg_no'], email=data['email'],
                first_name=data['first_name'], last_name=data['last_name'],
                password=data['password'], role=self.role)
            super().save_model(request, obj, form, change)

    def delete_model(self, request, obj):
        obj.user.delete()                 # removes the account; MySQL removes the profile row too


@admin.register(Student)
class StudentAdmin(PersonAdmin):
    role = 'student'
    create_form = StudentCreateForm
    list_display = ('student_id', 'reg_no', 'first_name','last_name', 'programme')
    list_filter = ('programme',)
    list_select_related = ('user', 'programme')
    search_fields = ('user__reg_no', 'user__first_name','user__last_name', 'user__email')
    autocomplete_fields = ('programme',)

    @admin.display(description='Registration no.', ordering='user__reg_no')
    def reg_no(self, obj):
        return obj.user.reg_no

@admin.register(Supervisor)
class SupervisorAdmin(PersonAdmin):
    role = 'supervisor'
    create_form = SupervisorCreateForm
    list_display = ('supervisor_id', 'reg_no', 'first_name', 'last_name',
                    'email', 'department')
    list_filter = ('department',)
    list_select_related = ('user', 'department')
    search_fields = ('user__reg_no', 'user__first_name', 'user__last_name',
                     'user__email')
    autocomplete_fields = ('department',)

    @admin.display(description='Staff no.', ordering='user__reg_no')
    def reg_no(self, obj):
        return obj.user.reg_no

    @admin.display(description='Email')
    def email(self, obj):
        return obj.user.email


# =====================================================================
#  Structure: school, department, programme, course
# =====================================================================
@admin.register(School)
class SchoolAdmin(SafeDBMixin, admin.ModelAdmin):
    list_display = ('school_id', 'name')
    search_fields = ('name',)


@admin.register(Department)
class DepartmentAdmin(SafeDBMixin, admin.ModelAdmin):
    list_display = ('department_id', 'name', 'school')
    list_filter = ('school',)
    search_fields = ('name',)
    autocomplete_fields = ('school',)


@admin.register(Programme)
class ProgrammeAdmin(SafeDBMixin, admin.ModelAdmin):
    list_display = ('programme_id', 'name', 'department')
    list_filter = ('department',)
    search_fields = ('name',)
    autocomplete_fields = ('department',)


@admin.register(Course)
class CourseAdmin(SafeDBMixin, admin.ModelAdmin):
    list_display = ('code', 'title', 'programme')
    list_filter = ('programme',)
    search_fields = ('code', 'title')
    autocomplete_fields = ('programme',)


@admin.register(Technology)
class TechnologyAdmin(SafeDBMixin, admin.ModelAdmin):
    list_display = ('technology_id', 'name')
    search_fields = ('name',)


# =====================================================================
#  Projects: everything about one project on one page
# =====================================================================
class LimitedFormSet(forms.BaseInlineFormSet):
    """Refuses more than `limit` rows (Django's own validate_max is ignored by inlines)."""
    limit = None
    limit_message = ''

    def clean(self):
        super().clean()
        used = 0
        for form in self.forms:
            data = getattr(form, 'cleaned_data', {})
            if data and not data.get('DELETE'):
                used += 1
        if self.limit is not None and used > self.limit:
            raise forms.ValidationError(self.limit_message)


class MemberFormSet(LimitedFormSet):
    limit = 5
    limit_message = 'A project can have at most 5 students.'

    def clean(self):
        super().clean()
        leaders = 0
        for form in self.forms:
            data = getattr(form, 'cleaned_data', {})
            if data and not data.get('DELETE') and data.get('is_leader'):
                leaders += 1
        if leaders > 1:
            raise forms.ValidationError('A project can have only one leader.')


class SupervisorFormSet(LimitedFormSet):
    limit = 2
    limit_message = 'A project can have only two supervisors.'


class MemberInline(admin.TabularInline):
    model = ProjectMember
    formset = MemberFormSet
    extra = 0
    max_num = 5
    autocomplete_fields = ('student',)


class SupervisorInline(admin.TabularInline):
    model = ProjectSupervisor
    formset = SupervisorFormSet
    extra = 0
    max_num = 2                    # same rule as the MySQL trigger
    autocomplete_fields = ('supervisor',)


class TechnologyInline(admin.TabularInline):
    model = ProjectTechnology
    extra = 0
    autocomplete_fields = ('technology',)


class MilestoneInline(admin.TabularInline):
    model = Milestone
    extra = 0


class DocumentInline(admin.TabularInline):
    model = Document
    extra = 0


@admin.action(description='Mark selected as Approved')
def mark_approved(modeladmin, request, queryset):
    modeladmin.message_user(request, f'{queryset.update(status="Approved")} project(s) approved.')


@admin.action(description='Mark selected as Rejected')
def mark_rejected(modeladmin, request, queryset):
    modeladmin.message_user(request, f'{queryset.update(status="Rejected")} project(s) rejected.')


@admin.action(description='Mark selected as Ongoing')
def mark_ongoing(modeladmin, request, queryset):
    modeladmin.message_user(request, f'{queryset.update(status="Ongoing")} project(s) set to Ongoing.')


class ProjectAdminForm(forms.ModelForm):
    status = choice_field(STATUSES)

    class Meta:
        model = Project
        fields = ['title', 'area', 'academic_year', 'status', 'programme', 'is_group']

    def clean(self):
        cleaned = super().clean()
        title = cleaned.get('title')
        academic_year = cleaned.get('academic_year')
        if title and academic_year:
            existing = Project.objects.filter(
                title__iexact=title,
                academic_year=academic_year,
            )
            if self.instance.pk:
                existing = existing.exclude(pk=self.instance.pk)
            if existing.exists():
                self.add_error(
                    'title',
                    f'A project with this title already exists for academic year {academic_year}.',
                )
        return cleaned


@admin.register(Project)
class ProjectAdmin(SafeDBMixin, admin.ModelAdmin):
    form = ProjectAdminForm
    list_display = ('project_id', 'title', 'area', 'academic_year', 'status', 'is_group', 'programme')
    list_filter = ('status', 'academic_year', 'is_group', 'programme')
    list_select_related = ('programme',)
    search_fields = ('title', 'area')
    autocomplete_fields = ('programme',)
    inlines = [MemberInline, SupervisorInline, TechnologyInline, MilestoneInline, DocumentInline]
    actions = [mark_approved, mark_rejected, mark_ongoing, export_as_csv]


# link tables, also available on their own
@admin.register(ProjectMember)
class ProjectMemberAdmin(SafeDBMixin, admin.ModelAdmin):
    list_display = ('member_id', 'project', 'student', 'is_leader')
    list_filter = ('is_leader',)
    autocomplete_fields = ('project', 'student')


@admin.register(ProjectSupervisor)
class ProjectSupervisorAdmin(SafeDBMixin, admin.ModelAdmin):
    list_display = ('id', 'project', 'supervisor')
    autocomplete_fields = ('project', 'supervisor')


@admin.register(ProjectTechnology)
class ProjectTechnologyAdmin(SafeDBMixin, admin.ModelAdmin):
    list_display = ('id', 'project', 'technology')
    autocomplete_fields = ('project', 'technology')


# =====================================================================
#  Milestones, submissions, assessment
# =====================================================================
@admin.register(Milestone)
class MilestoneAdmin(SafeDBMixin, admin.ModelAdmin):
    list_display = ('milestone_id', 'project', 'title', 'due_date')
    list_filter = ('due_date',)
    search_fields = ('title', 'project__title')
    autocomplete_fields = ('project',)


@admin.register(Submission)
class SubmissionAdmin(SafeDBMixin, admin.ModelAdmin):
    list_display = ('submission_id', 'milestone', 'file_path', 'submitted_at')
    search_fields = ('milestone__title', 'milestone__project__title', 'file_path')
    autocomplete_fields = ('milestone',)


class AssessmentForm(forms.ModelForm):
    marks = forms.IntegerField(min_value=0, max_value=100, help_text='From 0 to 100.')

    class Meta:
        model = Assessment
        fields = ['submission', 'assessor', 'marks', 'feedback']


@admin.register(Assessment)
class AssessmentAdmin(SafeDBMixin, admin.ModelAdmin):
    form = AssessmentForm
    list_display = ('assessment_id', 'submission', 'assessor', 'marks', 'assessed_at')
    list_filter = ('assessor',)
    autocomplete_fields = ('submission', 'assessor')
    actions = [export_as_csv]


# =====================================================================
#  Documents, access log, notifications
# =====================================================================
@admin.register(Document)
class DocumentAdmin(SafeDBMixin, admin.ModelAdmin):
    list_display = ('document_id', 'title', 'project', 'file_path')
    search_fields = ('title', 'project__title')
    autocomplete_fields = ('project',)


@admin.register(AccessLog)
class AccessLogAdmin(SafeDBMixin, admin.ModelAdmin):
    """A record of who opened or downloaded what. It is history, so it cannot be added or edited."""
    list_display = ('log_id', 'document', 'user', 'action', 'accessed_at')
    list_filter = ('action',)
    list_select_related = ('document', 'user')
    search_fields = ('document__title', 'user__reg_no')
    actions = [export_as_csv]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Notification)
class NotificationAdmin(SafeDBMixin, admin.ModelAdmin):
    list_display = ('notification_id', 'supervisor', 'project', 'message', 'is_read', 'created_at')
    list_filter = ('is_read',)
    autocomplete_fields = ('supervisor', 'project')
    
    
# ---------------- Announcements and student notifications (admin site) ----------------
from .models import Announcement, AnnouncementTarget, StudentNotification


class AnnouncementTargetInline(admin.TabularInline):
    model = AnnouncementTarget
    extra = 0
    autocomplete_fields = []
    raw_id_fields = ('project',)


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ('title', 'supervisor', 'groups_sent', 'created_at')
    search_fields = ('title', 'message', 'supervisor__user__first_name', 'supervisor__user__last_name')
    list_filter = ('created_at',)
    raw_id_fields = ('supervisor',)
    inlines = [AnnouncementTargetInline]

    @admin.display(description='Sent to (projects)')
    def groups_sent(self, obj):
        return obj.targets.count()


@admin.register(StudentNotification)
class StudentNotificationAdmin(admin.ModelAdmin):
    list_display = ('student', 'kind', 'short_message', 'is_read', 'created_at')
    list_filter = ('kind', 'is_read', 'created_at')
    search_fields = ('message', 'student__user__first_name', 'student__user__last_name',
                     'student__user__reg_no')
    raw_id_fields = ('student', 'project', 'announcement')

    @admin.display(description='Message')
    def short_message(self, obj):
        return obj.message[:80]
    
from .models import StudentSupervisor


@admin.register(StudentSupervisor)
class StudentSupervisorAdmin(admin.ModelAdmin):
    list_display = ('student', 'supervisor', 'assigned_at')
    search_fields = ('student__user__reg_no', 'student__user__first_name', 'student__user__last_name')
    raw_id_fields = ('student', 'supervisor')
# Register your models here.
