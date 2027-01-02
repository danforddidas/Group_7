import django.db.models.deletion
from django.db import migrations, models


def create_announcement_tables(apps, schema_editor):
    connection = schema_editor.connection
    tables = set(connection.introspection.table_names(connection.cursor()))
    with connection.cursor() as cursor:
        if 'announcement' not in tables:
            cursor.execute(
                "CREATE TABLE announcement ("
                "announcement_id INT AUTO_INCREMENT PRIMARY KEY, "
                "supervisor_id INT NULL, "
                "created_by_id INT NULL, "
                "title VARCHAR(200) NOT NULL, "
                "message TEXT NOT NULL, "
                "file_path VARCHAR(255) NULL, "
                "created_at DATETIME(6) NOT NULL"
                ")"
            )
        else:
            cursor.execute(
                "SELECT COUNT(*) FROM information_schema.COLUMNS "
                "WHERE TABLE_SCHEMA = DATABASE() "
                "AND TABLE_NAME = 'announcement' "
                "AND COLUMN_NAME = 'supervisor_id'"
            )
            if cursor.fetchone()[0]:
                cursor.execute(
                    "ALTER TABLE announcement "
                    "MODIFY COLUMN supervisor_id INT NULL"
                )
            cursor.execute(
                "SELECT COUNT(*) FROM information_schema.COLUMNS "
                "WHERE TABLE_SCHEMA = DATABASE() "
                "AND TABLE_NAME = 'announcement' "
                "AND COLUMN_NAME = 'created_by_id'"
            )
            if not cursor.fetchone()[0]:
                cursor.execute(
                    "ALTER TABLE announcement "
                    "ADD COLUMN created_by_id INT NULL"
                )

        if 'announcement_target' not in tables:
            cursor.execute(
                "CREATE TABLE announcement_target ("
                "id INT AUTO_INCREMENT PRIMARY KEY, "
                "announcement_id INT NOT NULL, "
                "project_id INT NOT NULL"
                ")"
            )

        if 'student_notification' not in tables:
            cursor.execute(
                "CREATE TABLE student_notification ("
                "notification_id INT AUTO_INCREMENT PRIMARY KEY, "
                "student_id INT NOT NULL, "
                "project_id INT NULL, "
                "announcement_id INT NULL, "
                "kind VARCHAR(20) NOT NULL, "
                "message VARCHAR(600) NOT NULL, "
                "is_read BOOLEAN NOT NULL DEFAULT FALSE, "
                "created_at DATETIME(6) NOT NULL"
                ")"
            )


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0004_announcement_announcementtarget_studentnotification'),
    ]

    operations = [
        migrations.AlterField(
            model_name='announcement',
            name='supervisor',
            field=models.ForeignKey(
                blank=True,
                db_column='supervisor_id',
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name='announcements',
                to='core.supervisor',
            ),
        ),
        migrations.AddField(
            model_name='announcement',
            name='created_by',
            field=models.ForeignKey(
                blank=True,
                db_column='created_by_id',
                null=True,
                on_delete=django.db.models.deletion.DO_NOTHING,
                related_name='created_announcements',
                to='core.user',
            ),
        ),
        migrations.RunPython(create_announcement_tables, migrations.RunPython.noop),
    ]
