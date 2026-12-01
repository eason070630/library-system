from django.db import migrations

RIGHTS = [
    ('payments.manage', 'Verify member payments and manage payment records', 'Payment Management'),
    ('delivery.manage', 'Manage member book delivery requests and statuses', 'Delivery Management'),
]


def add_rights(apps, schema_editor):
    AccessRight = apps.get_model('accounts', 'AccessRight')
    Role = apps.get_model('accounts', 'Role')
    for code, label, module in RIGHTS:
        right, _ = AccessRight.objects.get_or_create(
            code=code, defaults={'label': label, 'module': module})
        for role_name in ('Administrator', 'Librarian'):
            role = Role.objects.filter(name=role_name).first()
            if role:
                role.rights.add(right)


def remove_rights(apps, schema_editor):
    AccessRight = apps.get_model('accounts', 'AccessRight')
    AccessRight.objects.filter(code__in=[item[0] for item in RIGHTS]).delete()


class Migration(migrations.Migration):
    dependencies = [('accounts', '0003_borrowing_rights')]
    operations = [migrations.RunPython(add_rights, remove_rights)]
