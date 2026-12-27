from django.db import models
from django.contrib.auth.base_user import (
    AbstractBaseUser,
    BaseUserManager
)
from django.utils import timezone


# Create your models here.


class School(models.Model):
    school_id = models.AutoField(primary_key=True)
    name      = models.CharField(max_length=200 ,unique = True )
    
    class Meta:
        managed = False
        db_table = 'school'
        
    def __str__(self):
        return self.name
    
class Department(models.Model):
    department_id = models.AutoField(primary_key=True)
    school = models.ForeignKey(School,models.DO_NOTHING,db_column = 'school_id',
                               related_name='departments'
                               )
    name = models.CharField(max_length=200)
    
    class Meta:
        managed = False
        db_table = 'department'
        
    def __str__(self):
        return self.name


class Programme(models.Model):
    programme_id =models.AutoField(primary_key=True)
    department =models.ForeignKey(Department,models.DO_NOTHING,
                                db_column='department_id', related_name= 'programmes'
                                )
    name = models.CharField( max_length=50)
    
    class Meta:
        managed = False
        db_table = 'programme'
        
    def __str__(self):
        return self.name

class Course(models.Model):
    course_id = models.AutoField(primary_key=True)

    programme = models.ForeignKey(
        'Programme',
        on_delete=models.CASCADE,
        db_column='programme_id'
    )

    code = models.CharField(max_length=20)
    title = models.CharField(max_length=100)

    class Meta:
        managed = False
        db_table = 'course'

    def __str__(self):
        return self.title
    
class UserManager(BaseUserManager):
            def create_user(self,reg_no,email,first_name,last_name,password =None, role='student'):
                user =self.model(
                    reg_no = reg_no,
                    email =self.normalize_email(email),
                    first_name =first_name,
                    last_name = last_name,
                    role =role,
                )
                user.set_password(password)
                user.save(using =self._db)
                return user
            def create_superuser(self,reg_no,email,first_name,last_name , password=None):
                return self.create_user(reg_no,email,first_name,last_name,password,role ='admin')
            
            
            
class  User(AbstractBaseUser):
    user_id =models.AutoField(primary_key=True)
    reg_no =models.CharField(max_length=200, unique = True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length =100)
    email =models.EmailField(max_length=100, unique = True)
    role = models.CharField(max_length=200)
    created_at =models.DateTimeField(default=timezone.now)
    last_login = None
    
    
    objects =UserManager()
    USERNAME_FIELD = 'reg_no'
    REQUIRED_FIELDS = ['email', 'first_name', 'last_name']

    class Meta:
        managed = False
        db_table = 'user'
    
    USERNAME_FIELD ='reg_no'
    REQUIRED_FIELDS =['email','first_name','last_name']
       
    @property
    def is_staff(self):
        return self.role == 'admin'

    @property
    def is_superuser(self):
        return self.role == 'admin'

    def has_perm(self, perm, obj=None):
        return self.role == 'admin'

    def has_module_perms(self, app_label):
        return self.role == 'admin'

    @property
    def full_name(self):
        return f'{self.first_name} {self.last_name}'.strip()
    
    class Meta:
        managed = False
        db_table = 'user'
        
    def __str__(self):
        return f'{self.reg_no} - {self.full_name}'
    
    

class Student(models.Model):
    student_id = models.AutoField(primary_key=True)
    user = models.OneToOneField(User,models.DO_NOTHING,db_column='user_id'
                                ,related_name='students'
                                )
    programme = models.ForeignKey(Programme,models.DO_NOTHING,db_column ='programme_id'
                                  ,related_name ='students'
                                  )
    class Meta:
        managed = False
        db_table = 'student'
        
    def __str__(self):
        return str(self.user)
    
    

class Supervisor(models.Model):
    supervisor_id = models.AutoField(primary_key=True)
    user = models.OneToOneField(User,models.DO_NOTHING,db_column='user_id',
                                related_name ='supervisors'
                                )
    department = models.ForeignKey(Department,models.DO_NOTHING,db_column='department_id',
                                   related_name='supervisor'
                                   )
    class Meta:
        managed = False
        db_table = 'supervisor'
        
    def __str__(self):
        return str(self.user)
    
    
class Project(models.Model):
    project_id = models.AutoField(primary_key=True)
    title = models.CharField(max_length=200)
    area = models.CharField(max_length=200)
    academic_year =models.CharField(max_length=9)
    status = models.CharField(max_length=20, default='Ongoing')
    course = models.ForeignKey(Course,models.DO_NOTHING,db_column='course_id'
                               ,related_name = 'projects'
                               )
    is_group = models.BooleanField(default=False)
    created_at =models.DateTimeField(default=timezone.now)
    
    class Meta:
        managed = False
        db_table = 'project'
        
    def __str__(self):
        return self.title
    
    
class ProjectMember(models.Model):
        member_id = models.AutoField(primary_key = True)
        project = models.ForeignKey(Project,models.DO_NOTHING, db_column='project_id'
                                    ,related_name='members'
                                    )
        student = models.OneToOneField(Student,models.DO_NOTHING,db_column ='student_id'
                                    ,related_name='membership'
                                    )
        is_leader = models.BooleanField(default=False)
        
        class meta:
            managed =False
            db_table ='project_member'
            
            
class ProjectSupervisor(models.Model):
    id = models.AutoField(primary_key=True)

    project = models.ForeignKey(
        'Project',
        on_delete=models.CASCADE,
        db_column='project_id'
    )

    supervisor = models.ForeignKey(
        'Supervisor',
        on_delete=models.CASCADE,
        db_column='supervisor_id'
    )

    class Meta:
        managed = False
        db_table = 'project_supervisor'
        unique_together = (('project', 'supervisor'),)

    def __str__(self):
        return str(self.id)
        
class Technology(models.Model):
    technology_id =models.AutoField(primary_key=True)
    name = models.CharField(max_length=200 , unique=True)
    
    class Meta:
        managed = False
        db_table = 'technology'
        
    def __str__(self):
        return self.name
    
    

class ProjectTechnology(models.Model):
        id = models.AutoField(primary_key=True)
        project =models.ForeignKey(Project,models.DO_NOTHING,db_column='project_id'
                                ,related_name='project_technologies'
                                )
        technology = models.ForeignKey(Technology,models.DO_NOTHING,db_column='technology_id',
                                    related_name='project_technologies'
                                    )
        class Meta:
            managed = False
            db_table ='project_technology'
            
class Milestone(models.Model):
            milestone_id =models.AutoField(primary_key= True)
            project = models.ForeignKey(Project,models.DO_NOTHING,db_column='project_id'
                                        ,related_name='milestone'
                                        )
            title =models.CharField(max_length=100)
            due_date = models.DateField()
            class Meta:
                managed = False
                db_table = 'milestone'
                
            def __str__(self):
                return self.title


class Submission(models.Model):
            submission_id = models.AutoField(primary_key=True)
            milestone =models.ForeignKey(Milestone,models.DO_NOTHING, db_column ='milestone_id',
                                        related_name='submissions'
                                        )
            file_path =models.CharField(max_length=100)
            submitted_at =models.DateTimeField(default=timezone.now)
            
            class Meta:
                managed = False
                db_table ='submission'
            def __str__(self):
                return f'{self.milestone}(submission{self.submission_id})'
    
class Assessment(models.Model):
    assessment_id = models.AutoField(primary_key=True)

    submission = models.ForeignKey(
        'Submission',
        on_delete=models.CASCADE,
        db_column='submission_id'
    )

    assessor = models.ForeignKey(
        'Supervisor',
        on_delete=models.CASCADE,
        db_column='assessor_id'
    )

    marks = models.DecimalField(max_digits=5, decimal_places=2)
    feedback = models.TextField(null=True, blank=True)
    assessed_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = 'assessment'
        
class Document(models.Model):
            document_id =models.AutoField(primary_key =True)
            project =models.ForeignKey(Project,models.DO_NOTHING,db_column='project_id',
                                    related_name='documents'
                                    )
            title = models.CharField(max_length=200)
            file_path =models.CharField(max_length=150)
            
            class Meta:
                managed =False
                db_table = 'document'
                
            def __str__(self):
                return self.title
            
class AccessLog(models.Model):
    log_id = models.AutoField(primary_key=True)

    document = models.ForeignKey(
        'Document',
        on_delete=models.CASCADE,
        db_column='document_id'
    )

    user = models.ForeignKey(
        'User',
        on_delete=models.CASCADE,
        db_column='user_id'
    )

    action = models.CharField(max_length=10)
    accessed_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = 'access_log'

    def __str__(self):
        return str(self.log_id)
        
    
class Notification(models.Model):
    notification_id = models.AutoField(primary_key=True)

    supervisor = models.ForeignKey(
        'Supervisor',
        on_delete=models.CASCADE,
        db_column='supervisor_id'
    )

    project = models.ForeignKey(
        'Project',
        on_delete=models.CASCADE,
        db_column='project_id'
    )

    message = models.CharField(max_length=255)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = 'notification'

    def __str__(self):
        return str(self.notification_id)