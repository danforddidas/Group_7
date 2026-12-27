from django.test import SimpleTestCase

from .models import User
from .serializers import UserSerializer


class UserSerializerTests(SimpleTestCase):
    def test_serializes_full_name_from_first_and_last_names(self):
        user = User(
            reg_no='test-user',
            first_name='Test',
            last_name='User',
            email='test@example.com',
            role='student',
        )

        self.assertEqual(UserSerializer(user).data['full_name'], 'Test User')
