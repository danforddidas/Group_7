import re
from django.core.exceptions import ValidationError


class StrongPasswordValidator:
    def validate(self, password, user=None):
        errors = []
        if not re.search(r'[A-Z]', password):
            errors.append('at least one uppercase letter')
        if not re.search(r'[a-z]', password):
            errors.append('at least one lowercase letter')
        if not re.search(r'\d', password):
            errors.append('at least one number')
        if not re.search(r'[^A-Za-z0-9]', password):
            errors.append('at least one special character (for example @, #, !)')
        if errors:
            raise ValidationError('Password must contain ' + ', '.join(errors) + '.')

    def get_help_text(self):
        return 'Use at least 8 characters with uppercase, lowercase, a number and a special character.'