"""Run from the backend folder:  python patch_features.py"""
import pathlib, sys

base = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else 'core')


def load(name):
    return (base / name).read_text(encoding='utf-8')


def save(name, text):
    (base / name).write_text(text, encoding='utf-8')


def swap(name, text, old, new, label):
    n = text.count(old)
    if n != 1:
        print(f'  !! {name}: {label}: expected 1 match, found {n}')
        return text
    print(f'  ok {name}: {label}')
    return text.replace(old, new)


# ------------------------------------------------------------------ models.py
s = load('models.py')
s = swap('models.py', s,
         "    title = models.CharField(max_length=200)\n    area = models.CharField(max_length=100)",
         "    title = models.CharField(max_length=200, unique=True)\n    area = models.CharField(max_length=100)",
         'unique project title')
s = swap('models.py', s,
         "    is_group = models.BooleanField(default=False)\n    created_at = models.DateTimeField(default=timezone.now)\n\n    class Meta:\n        managed = False\n        db_table = 'project'",
         "    is_group = models.BooleanField(default=False)\n    group_no = models.CharField(max_length=20, unique=True, null=True, blank=True)\n    created_at = models.DateTimeField(default=timezone.now)\n\n    class Meta:\n        managed = False\n        db_table = 'project'",
         'group_no field')
s = swap('models.py', s,
         "    is_leader = models.BooleanField(default=False)\n\n    class Meta:\n        managed = False\n        db_table = 'project_member'",
         "    is_leader = models.BooleanField(default=False)\n    added_at = models.DateTimeField(default=timezone.now)\n\n    class Meta:\n        managed = False\n        db_table = 'project_member'",
         'added_at field')
if 'class Announcement(' not in s:
    s = s.rstrip('\n') + '''


# ---------------- Announcements and student notifications ----------------
class Announcement(models.Model):
    announcement_id = models.AutoField(primary_key=True)
    supervisor = models.ForeignKey(Supervisor, models.DO_NOTHING, db_column='supervisor_id',
                                   related_name='announcements')
    title = models.CharField(max_length=200)
    message = models.TextField()
    file_path = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        managed = False
        db_table = 'announcement'

    def __str__(self):
        return self.title


class AnnouncementTarget(models.Model):
    id = models.AutoField(primary_key=True)
    announcement = models.ForeignKey(Announcement, models.DO_NOTHING, db_column='announcement_id',
                                     related_name='targets')
    project = models.ForeignKey(Project, models.DO_NOTHING, db_column='project_id',
                                related_name='announcement_targets')

    class Meta:
        managed = False
        db_table = 'announcement_target'


class StudentNotification(models.Model):
    notification_id = models.AutoField(primary_key=True)
    student = models.ForeignKey(Student, models.DO_NOTHING, db_column='student_id',
                                related_name='notifications')
    project = models.ForeignKey(Project, models.DO_NOTHING, db_column='project_id',
                                null=True, blank=True, related_name='student_notifications')
    announcement = models.ForeignKey(Announcement, models.DO_NOTHING, db_column='announcement_id',
                                     null=True, blank=True, related_name='student_notifications')
    kind = models.CharField(max_length=20)          # ADDED or ANNOUNCEMENT
    message = models.CharField(max_length=600)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        managed = False
        db_table = 'student_notification'
'''
    print('  ok models.py: added Announcement, AnnouncementTarget, StudentNotification')
else:
    print('  -- models.py: announcement models already there')
save('models.py', s)

# ------------------------------------------------------------- serializers.py
s = load('serializers.py')
if 'from .helpers import' not in s:
    s = swap('serializers.py', s, "from rest_framework import serializers\n",
             "from rest_framework import serializers\n\nfrom .helpers import (\n    STUDENT_REG_HELP, counts_text, is_valid_student_reg, next_group_no,\n    normalize_student_reg, notify_group_members, supervision_counts,\n)\n",
             'import helpers')
s = swap('serializers.py', s,
         "    def validate_reg_no(self, value):\n        value = value.strip()\n",
         "    def validate_reg_no(self, value):\n        value = normalize_student_reg(value)\n        if not is_valid_student_reg(value):\n            raise serializers.ValidationError(STUDENT_REG_HELP)\n",
         'student reg number format')
s = swap('serializers.py', s,
         "fields = ['student_id', 'reg_no', 'full_name', 'is_leader']",
         "fields = ['student_id', 'reg_no', 'full_name', 'is_leader', 'added_at']",
         'members show added_at')
s = swap('serializers.py', s,
         "'project_id', 'title', 'area', 'academic_year', 'status', 'is_group',\n",
         "'project_id', 'title', 'area', 'academic_year', 'status', 'is_group', 'group_no',\n",
         'projects show group_no')
s = swap('serializers.py', s,
         "    # ----- field checks -----\n    def validate_title(self, value):\n        return value.strip()",
         "    # ----- field checks -----\n    def validate_title(self, value):\n        value = ' '.join(value.split())\n        if Project.objects.filter(title__iexact=value).exists():\n            raise serializers.ValidationError(\n                'A project with this title already exists. Choose a different title.')\n        return value",
         'unique title check')

start = s.find("    # ----- save everything or nothing -----")
end = s.find("# ---------- Notifications (for supervisors) ----------")
if start == -1 or end == -1:
    print('  !! serializers.py: could not find the create() block')
else:
    new_create = '''    # ----- save everything or nothing -----
    def create(self, validated):
        leader = self._leader()
        for attempt in range(5):
            try:
                return self._save(leader, validated)
            except IntegrityError as e:
                text = str(e)
                if 'group_no' in text and attempt < 4:
                    continue          # two groups took the same number together: try the next one
                if 'uq_project_title' in text:
                    raise serializers.ValidationError(
                        {'title': ['A project with this title already exists. Choose a different title.']})
                # MySQL UNIQUE(student_id) fired: someone joined another project at the same moment
                raise serializers.ValidationError(
                    'A student in this list was just added to another project. Please try again.')

    @transaction.atomic
    def _save(self, leader, validated):
        is_group = validated['is_group']
        project = Project.objects.create(
            title=validated['title'],
            area=validated['area'],
            academic_year=validated['academic_year'],
            programme=validated['programme'],
            is_group=is_group,
            group_no=next_group_no(validated['academic_year']) if is_group else None,
        )
        ProjectMember.objects.create(project=project, student=leader, is_leader=True)
        for student in validated['members']:
            ProjectMember.objects.create(project=project, student=student)

        supervisors = list(Supervisor.objects.filter(pk__in=validated['supervisor_ids']))
        for sup in supervisors:
            ProjectSupervisor.objects.create(project=project, supervisor=sup)
        for tech_id in validated['technology_ids']:
            ProjectTechnology.objects.create(project=project, technology_id=tech_id)

        # supervisors: new project + how many individual / group projects they have now
        label = f'group {project.group_no}' if is_group else 'individual project'
        for sup in supervisors:
            Notification.objects.create(
                supervisor=sup, project=project,
                message=(f'New {label} submitted: {project.title} (leader {leader.user.full_name}). '
                         + counts_text(supervision_counts(sup)))[:255],
            )
        # students: who added them, when, which group, who is in it, who supervises it
        notify_group_members(project, leader, validated['members'], supervisors)
        return project


'''
    s = s[:start] + new_create + s[end:]
    print('  ok serializers.py: create() rewritten')
save('serializers.py', s)

# ------------------------------------------------------------------- admin.py
s = load('admin.py')
if 'from .helpers import' not in s:
    s = s.replace("from .models import", "from .helpers import (\n    STUDENT_REG_HELP, is_valid_staff_no, is_valid_student_reg, normalize_student_reg, staff_no_help,\n)\nfrom .models import", 1)
    print('  ok admin.py: import helpers')
s = swap('admin.py', s,
         "class StudentCreateForm(PersonCreateForm):\n",
         "class StudentCreateForm(PersonCreateForm):\n    def clean_reg_no(self):\n        value = normalize_student_reg(super().clean_reg_no())\n        if not is_valid_student_reg(value):\n            raise forms.ValidationError(STUDENT_REG_HELP)\n        return value\n\n",
         'student number format in admin')
s = swap('admin.py', s,
         "class SupervisorCreateForm(PersonCreateForm):\n",
         "class SupervisorCreateForm(PersonCreateForm):\n    def clean_reg_no(self):\n        value = super().clean_reg_no()\n        if not is_valid_staff_no(value):\n            raise forms.ValidationError(staff_no_help())\n        return value\n\n",
         'staff number format in admin')
save('admin.py', s)