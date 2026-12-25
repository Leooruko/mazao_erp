"""Create (or refresh) the Mazao demo sign-in accounts.

Each account is an existing staff member (so the AI backend and Power BI see
their real scope) made a Django superuser, which is what opens the management
dashboard in the web app. Safe to run more than once.
"""
from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError

from authentication.models import UserProfile
from loans.models import Staff


class Command(BaseCommand):
    help = 'Create the Mazao demo management accounts from staff records.'

    def handle(self, *args, **options):
        usernames = getattr(settings, 'DEMO_ADMIN_USERNAMES', [])
        if not usernames:
            raise CommandError('DEMO_ADMIN_USERNAMES is empty.')

        for username in usernames:
            staff = (
                Staff.objects.select_related('role', 'branch')
                .filter(username__iexact=username, is_active=True)
                .first()
            )
            if staff is None or not staff.email:
                self.stdout.write(self.style.WARNING(f'Skipped {username}: no active staff row with an email.'))
                continue

            user = User.objects.filter(username__iexact=username).first()
            if user is None:
                user = User(username=username.lower())
            user.email = staff.email.strip()
            parts = (staff.full_name or '').split(' ', 1)
            user.first_name = parts[0]
            user.last_name = parts[1] if len(parts) > 1 else ''
            user.is_superuser = True
            user.is_staff = True
            user.is_active = True
            user.set_unusable_password()
            user.save()
            UserProfile.objects.update_or_create(user=user, defaults={'role': 'admin'})

            where = staff.branch.branch_name if staff.branch_id else 'all regions' if staff.role.role_name == 'General Manager' else 'own region'
            self.stdout.write(self.style.SUCCESS(
                f'{user.email:<32} {staff.role.role_name:<17} ({where})'
            ))

        code = getattr(settings, 'DEMO_LOGIN_CODE', '')
        if code:
            self.stdout.write(f'Sign-in code for every account: {code}')
