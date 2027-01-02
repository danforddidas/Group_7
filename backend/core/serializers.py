import re

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import (
    AccessLog, Assessment, Course, Document, Milestone, Notification, Programme,
    Project, ProjectMember, ProjectSupervisor, ProjectTechnology, Student,
    Submission, Supervisor, Technology, User,
)
from .helpers import (
    STUDENT_REG_HELP, counts_text, is_valid_student_reg, next_group_no,
    normalize_student_reg, notify_group_members, supervision_counts,
)


# ---------- Lists used by the registration form ----------
class ProgrammeSerializer(serializers.ModelSerializer):
    department = serializers.CharField(source='department.name', read_only=True)

    class Meta:
        model = Programme
        fields = ['programme_id', 'name', 'department']


class CourseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Course
        fields = ['course_id', 'code', 'title', 'programme']


# ---------- User information returned to React ----------
class UserSerializer(serializers.ModelSerializer):
    profile = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['user_id', 'reg_no', 'full_name', 'email', 'role', 'profile']

    def get_profile(self, user):
        if user.role == 'student' and hasattr(user, 'student'):
            return {
                'student_id': user.student.student_id,
                'programme_id': user.student.programme_id,
                'programme': user.student.programme.name,
            }
        if user.role == 'supervisor' and hasattr(user, 'supervisor'):
            return {
                'supervisor_id': user.supervisor.supervisor_id,
                'department': user.supervisor.department.name,
            }
        return None


# ---------- Registration (students) ----------
class RegisterSerializer(serializers.Serializer):
    reg_no = serializers.CharField(max_length=30)
    first_name = serializers.CharField(max_length=100)
    last_name = serializers.CharField(max_length=100)
    email = serializers.EmailField(max_length=100)
    password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)
    programme = serializers.PrimaryKeyRelatedField(queryset=Programme.objects.all())

    # --- duplicate checks ---
    def validate_reg_no(self, value):
        value = normalize_student_reg(value)
        if not is_valid_student_reg(value):
            raise serializers.ValidationError(STUDENT_REG_HELP)
        if User.objects.filter(reg_no__iexact=value).exists():
            raise serializers.ValidationError('This registration number is already registered.')
        return value

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError('This email is already registered.')
        return value

    # --- password checks ---
    def validate(self, attrs):
        if attrs['password'] != attrs['confirm_password']:
            raise serializers.ValidationError({'confirm_password': ['Passwords do not match.']})

        candidate = User(
            reg_no=attrs['reg_no'],
            first_name=attrs['first_name'],
            last_name=attrs['last_name'],
            email=attrs['email'],
        )
        try:
            validate_password(attrs['password'], user=candidate)
        except DjangoValidationError as e:
            raise serializers.ValidationError({'password': list(e.messages)})
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        validated_data.pop('confirm_password')
        programme = validated_data.pop('programme')
        try:
            user = User.objects.create_user(
                reg_no=validated_data['reg_no'],
                email=validated_data['email'],
                first_name=validated_data['first_name'],
                last_name=validated_data['last_name'],
                password=validated_data['password'],
                role='student',
            )
            student = Student.objects.create(user=user, programme=programme)
        except IntegrityError:
            # Last line of defence: MySQL UNIQUE rule (two requests at the same time)
            raise serializers.ValidationError(
                'This registration number or email is already registered.'
            )
        return user


# ---------- Login ----------
class LoginSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['role'] = user.role
        token['full_name'] = user.full_name
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        data['user'] = UserSerializer(self.user).data
        return data


# ---------- Technologies ----------
class TechnologySerializer(serializers.ModelSerializer):
    class Meta:
        model = Technology
        fields = ['technology_id', 'name']


# =====================================================================
#  PROJECTS
# =====================================================================
MAX_GROUP_SIZE = 5          # leader + 4 members (change if your lecturer says otherwise)
MAX_SUPERVISORS = 2         # same rule as the MySQL trigger


# ---------- Small read-only pieces ----------
class SupervisorBriefSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(source='user.full_name', read_only=True)
    email = serializers.CharField(source='user.email', read_only=True)
    department = serializers.CharField(source='department.name', read_only=True)

    class Meta:
        model = Supervisor
        fields = ['supervisor_id', 'full_name', 'email', 'department']


class MemberSerializer(serializers.ModelSerializer):
    student_id = serializers.IntegerField(source='student.student_id', read_only=True)
    reg_no = serializers.CharField(source='student.user.reg_no', read_only=True)
    full_name = serializers.CharField(source='student.user.full_name', read_only=True)
    group_number = serializers.SerializerMethodField()
    project_title = serializers.CharField(source='project.title', read_only=True)
    added_at = serializers.DateTimeField(read_only=True)

    class Meta:
        model = ProjectMember
        fields = ['student_id', 'reg_no', 'full_name', 'is_leader',
                  'group_number', 'project_title', 'added_at']

    def get_group_number(self, member):
        project = member.project
        if not project.is_group:
            return None
        return project.group_no


# ---------- Project: reading (search list + detail) ----------
class ProjectListSerializer(serializers.ModelSerializer):
    programme_name = serializers.CharField(source='programme.name', read_only=True)
    group_number = serializers.SerializerMethodField()
    technologies = serializers.SerializerMethodField()
    supervisors = serializers.SerializerMethodField()
    member_count = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = [
            'project_id', 'title', 'area', 'academic_year', 'status', 'is_group',
            'programme_name', 'group_no', 'group_number', 'technologies',
            'supervisors', 'member_count',
        ]

    def get_group_number(self, project):
        if not project.is_group:
            return None
        return project.group_no

    def get_technologies(self, project):
        return [pt.technology.name for pt in project.project_technologies.all()]

    def get_supervisors(self, project):
        return [ps.supervisor.user.full_name for ps in project.project_supervisors.all()]

    def get_member_count(self, project):
        return len(project.members.all())


class ProjectDetailSerializer(ProjectListSerializer):
    members = MemberSerializer(many=True, read_only=True)
    supervisor_details = serializers.SerializerMethodField()

    class Meta(ProjectListSerializer.Meta):
        fields = ProjectListSerializer.Meta.fields + ['members', 'supervisor_details', 'created_at']

    def get_supervisor_details(self, project):
        return SupervisorBriefSerializer(
            [ps.supervisor for ps in project.project_supervisors.all()], many=True
        ).data


# ---------- Project: submitting ----------
class ProjectCreateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200)
    area = serializers.CharField(max_length=100)
    academic_year = serializers.RegexField(
        r'^\d{4}/\d{4}$', max_length=9,
        error_messages={'invalid': 'Use the format 2025/2026.'},
    )
    programme = serializers.PrimaryKeyRelatedField(queryset=Programme.objects.all())
    is_group = serializers.BooleanField(default=False)
    # reg numbers of the OTHER members (the person submitting becomes the leader)
    member_reg_nos = serializers.ListField(
        child=serializers.CharField(max_length=30), required=False, default=list,
    )
    supervisor_ids = serializers.ListField(
        child=serializers.IntegerField(), allow_empty=False,
    )
    technology_ids = serializers.ListField(
        child=serializers.IntegerField(), required=False, default=list,
    )

    # ----- helper: the logged-in student -----
    def _leader(self):
        user = self.context['request'].user
        try:
            return user.student
        except Student.DoesNotExist:
            raise serializers.ValidationError('Only students can submit a project.')

    # ----- field checks -----
    def validate_title(self, value):
        value = ' '.join(value.split())
        if Project.objects.filter(title__iexact=value).exists():
            raise serializers.ValidationError(
                'A project with this title already exists. Choose a different title.'
            )
        return value

    def validate_supervisor_ids(self, ids):
        if len(set(ids)) != len(ids):
            raise serializers.ValidationError('The same supervisor was chosen twice.')
        if len(ids) > MAX_SUPERVISORS:
            raise serializers.ValidationError('A project can have only two supervisors.')
        found = set(Supervisor.objects.filter(pk__in=ids).values_list('pk', flat=True))
        missing = set(ids) - found
        if missing:
            raise serializers.ValidationError(f'Supervisor not found: {sorted(missing)}')
        return ids

    def validate_technology_ids(self, ids):
        ids = list(dict.fromkeys(ids))      # remove repeats, keep order
        found = set(Technology.objects.filter(pk__in=ids).values_list('pk', flat=True))
        missing = set(ids) - found
        if missing:
            raise serializers.ValidationError(f'Technology not found: {sorted(missing)}')
        return ids

    # ----- whole-form checks (the one-project-per-student rule) -----
    def validate(self, attrs):
        leader = self._leader()

        if ProjectMember.objects.filter(student=leader).exists():
            raise serializers.ValidationError(
                'You are already a member of a project. A student can be in only one project.'
            )

        reg_nos = [
            normalize_student_reg(reg)
            for reg in attrs.get('member_reg_nos', [])
            if reg.strip()
        ]
        lowered = [r.lower() for r in reg_nos]

        if not attrs['is_group']:
            if reg_nos:
                raise serializers.ValidationError(
                    {'member_reg_nos': ['An individual project cannot have other members.']}
                )
            attrs['members'] = []
            members = []

        else:
            if not reg_nos:
                raise serializers.ValidationError(
                    {'member_reg_nos': ['A group project needs at least one other member.']}
                )
            if len(set(lowered)) != len(lowered):
                raise serializers.ValidationError(
                    {'member_reg_nos': ['A registration number was entered twice.']}
                )
            if leader.user.reg_no.lower() in lowered:
                raise serializers.ValidationError(
                    {'member_reg_nos': ['Do not list yourself; you are added as the leader.']}
                )
            if len(reg_nos) + 1 > MAX_GROUP_SIZE:
                raise serializers.ValidationError(
                    {'member_reg_nos': [f'A group can have at most {MAX_GROUP_SIZE} students.']}
                )

            members, problems = [], []
            for reg in reg_nos:
                student = (Student.objects.select_related('user')
                           .filter(user__reg_no__iexact=reg).first())
                if student is None:
                    problems.append(f'{reg}: not registered in the system.')
                elif ProjectMember.objects.filter(student=student).exists():
                    problems.append(f'{reg}: already belongs to another project.')
                else:
                    members.append(student)
            if problems:
                raise serializers.ValidationError({'member_reg_nos': problems})

            attrs['members'] = members

        supervisors = list(Supervisor.objects.filter(pk__in=attrs['supervisor_ids']))
        member_count = 1 + len(members)
        capacity_errors = []
        for supervisor in supervisors:
            counts = supervision_counts(supervisor)
            if counts['students'] + member_count > 5:
                capacity_errors.append(
                    f'{supervisor.user.full_name} currently supervises {counts_text(counts)} '
                    'A supervisor can supervise at most 5 students.'
                )
        if capacity_errors:
            raise serializers.ValidationError({'supervisor_ids': capacity_errors})
        return attrs

    # ----- save everything or nothing -----
    def create(self, validated):
        leader = self._leader()
        supervisors = list(
            Supervisor.objects.filter(pk__in=validated['supervisor_ids'])
        )
        for attempt in range(5):
            try:
                with transaction.atomic():
                    group_no = (
                        next_group_no(validated['academic_year'])
                        if validated['is_group'] else None
                    )
                    project = Project.objects.create(
                        title=validated['title'],
                        area=validated['area'],
                        academic_year=validated['academic_year'],
                        programme=validated['programme'],
                        is_group=validated['is_group'],
                        group_no=group_no,
                    )
                    ProjectMember.objects.create(project=project, student=leader, is_leader=True)
                    for student in validated['members']:
                        ProjectMember.objects.create(project=project, student=student)

                    for supervisor in supervisors:
                        ProjectSupervisor.objects.create(project=project, supervisor=supervisor)
                        counts = supervision_counts(supervisor)
                        project_label = (
                            f'group {project.group_no}' if project.is_group
                            else 'individual project'
                        )
                        prefix = f'New {project_label} submitted: '
                        suffix = (
                            f' (leader {leader.user.full_name}). You now supervise '
                            f'{counts_text(counts)}'
                        )
                        title = validated['title']
                        available = 255 - len(prefix) - len(suffix)
                        if len(title) > available:
                            title = title[:max(0, available - 3)] + '...'
                        Notification.objects.create(
                            supervisor=supervisor,
                            project=project,
                            message=f'{prefix}{title}{suffix}',
                        )
                    for tech_id in validated['technology_ids']:
                        ProjectTechnology.objects.create(
                            project=project, technology_id=tech_id,
                        )
                    notify_group_members(project, leader, validated['members'], supervisors)
                return project
            except IntegrityError as error:
                message = str(error).lower()
                if 'uq_project_title' in message:
                    raise serializers.ValidationError({
                        'title': [
                            'A project with this title already exists. Choose a different title.'
                        ]
                    })
                if validated['is_group'] and (
                    'uq_project_group_no' in message or 'group_no' in message
                ):
                    if attempt < 4:
                        continue
                    raise serializers.ValidationError(
                        'Could not allocate a unique group number. Please try again.'
                    )
                raise serializers.ValidationError(
                    'A student in this list was just added to another project. Please try again.'
                )


# ---------- Notifications (for supervisors) ----------
class NotificationSerializer(serializers.ModelSerializer):
    project_title = serializers.CharField(source='project.title', read_only=True)

    class Meta:
        model = Notification
        fields = ['notification_id', 'project', 'project_title',
                  'message', 'is_read', 'created_at']


# =====================================================================
#  DOCUMENTS (F3)
# =====================================================================
ALLOWED_EXTENSIONS = {'.pdf', '.doc', '.docx', '.ppt', '.pptx', '.xls', '.xlsx',
                      '.txt', '.zip', '.png', '.jpg', '.jpeg'}
MAX_UPLOAD_MB = 20


class DocumentSerializer(serializers.ModelSerializer):
    """What React sees for one document (the server path is never shown)."""
    filename = serializers.SerializerMethodField()
    views = serializers.IntegerField(read_only=True, default=0)
    downloads = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Document
        fields = ['document_id', 'project', 'title', 'filename', 'views', 'downloads']

    def get_filename(self, doc):
        return doc.file_path.rsplit('/', 1)[-1].split('_', 1)[-1]


class DocumentUploadSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=150)
    file = serializers.FileField()

    def validate_title(self, value):
        return value.strip()

    def validate_file(self, f):
        import os
        ext = os.path.splitext(f.name)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise serializers.ValidationError(
                'File type not allowed. Use: ' + ', '.join(sorted(ALLOWED_EXTENSIONS)))
        if f.size > MAX_UPLOAD_MB * 1024 * 1024:
            raise serializers.ValidationError(f'The file is larger than {MAX_UPLOAD_MB} MB.')
        return f


# =====================================================================
#  MILESTONES, SUBMISSIONS, ASSESSMENT (F2)
# =====================================================================
class MilestoneSerializer(serializers.ModelSerializer):
    class Meta:
        model = Milestone
        fields = ['milestone_id', 'project', 'title', 'due_date']
        read_only_fields = ['milestone_id', 'project']

    def validate_title(self, value):
        return value.strip()


class AssessmentSerializer(serializers.ModelSerializer):
    assessor_name = serializers.CharField(source='assessor.user.full_name', read_only=True)
    marks = serializers.IntegerField(min_value=0, max_value=100)

    class Meta:
        model = Assessment
        fields = ['assessment_id', 'submission', 'assessor', 'assessor_name',
                  'marks', 'feedback', 'assessed_at']
        read_only_fields = ['assessment_id', 'submission', 'assessor', 'assessed_at']


class SubmissionSerializer(serializers.ModelSerializer):
    filename = serializers.SerializerMethodField()
    is_late = serializers.SerializerMethodField()
    assessments = AssessmentSerializer(many=True, read_only=True)

    class Meta:
        model = Submission
        fields = ['submission_id', 'milestone', 'filename', 'submitted_at',
                  'is_late', 'assessments']

    def get_filename(self, sub):
        return sub.file_path.rsplit('/', 1)[-1].split('_', 1)[-1]

    def get_is_late(self, sub):
        from django.utils import timezone
        return timezone.localtime(sub.submitted_at).date() > sub.milestone.due_date


class SubmissionUploadSerializer(serializers.Serializer):
    file = serializers.FileField()

    def validate_file(self, f):
        return DocumentUploadSerializer().validate_file(f)