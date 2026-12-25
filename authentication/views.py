from django.shortcuts import render
from django.conf import settings
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.db.models import Q
from django.utils.crypto import get_random_string
from rest_framework.response import Response
from rest_framework.decorators import api_view
from .models import EmailVerificationCode, UserProfile
from django.utils import timezone
from datetime import timedelta
from rest_framework.authtoken.models import Token
from django.contrib.auth import login, logout
from rest_framework.permissions import AllowAny
from rest_framework.decorators import api_view, permission_classes
from loans.models import Staff

TEST_USERNAME = getattr(settings, 'TEST_USERNAME', 'TEST_USER')
TEST_USER_CODE = getattr(settings, 'TEST_USER_VERIFICATION_CODE', '456782')
TEST_USER_EMAIL = getattr(settings, 'TEST_USER_EMAIL', 'testuser@mazao.demo')
# Mazao demo: one fixed sign-in code for every account, so presenters can log in
# without email. Empty string = normal random codes.
DEMO_LOGIN_CODE = getattr(settings, 'DEMO_LOGIN_CODE', '')
USER_DOES_NOT_EXIST = {'error': 'User does not exist'}

def sync_all_users():
    """Bulk-create Django users for every active staff member with an email.

    Mazao demo: the live ERP builds this list from its loan feed; the demo reads
    the same people straight from the staff table.
    """
    created_users = []
    existing_users = []
    for staff in Staff.objects.filter(is_active=True).exclude(email__isnull=True).exclude(email=''):
        username = (staff.username or '').strip().lower()
        if not username:
            continue
        if User.objects.filter(username__iexact=username).exists():
            existing_users.append(username)
            continue
        User.objects.create_user(username=username, email=staff.email.strip())
        created_users.append(username)
    for username in User.objects.filter(is_superuser=True).values_list('username', flat=True):
        if username and username not in existing_users:
            existing_users.append(username)
    return existing_users + created_users


def _normalise_username(username):
    if not username:
        return None
    if '\\' in username:
        return username.split('\\')[-1].lower()
    if '@' in username:
        return username.split('@')[0].lower()
    return username.lower()


def _find_django_user(username):
    """Locate an existing Django auth user by email or username without creating one."""
    if not username:
        return None
    if '@' in username:
        return User.objects.filter(email__iexact=username).first()
    user = User.objects.filter(username__iexact=username).first()
    if user:
        return user
    normalised = _normalise_username(username)
    return User.objects.filter(username__iexact=normalised).first() if normalised else None


def _delete_django_user(user):
    if not user:
        return
    Token.objects.filter(user=user).delete()
    EmailVerificationCode.objects.filter(user=user).delete()
    UserProfile.objects.filter(user=user).delete()
    user.delete()


def _resolve_staff(username):
    """Find an active staff row with a real email for the given login identity.

    Returns (staff, delivery_email) or (None, None).
    - Email login must match staff.email exactly (case-insensitive lookup).
    - Username login uses staff.username and delivers to staff.email from the DB.
    Inactive / missing staff are purged from Django Users when present.
    """
    if not username:
        return None, None

    normalised = _normalise_username(username)
    existing = _find_django_user(username)

    if normalised == TEST_USERNAME.lower():
        return None, TEST_USER_EMAIL

    if existing and existing.is_superuser and existing.email:
        return None, existing.email

    if '@' in username:
        # Only accept emails that exist on staff — never invent from local-part.
        staff = Staff.objects.filter(email__iexact=username).first()
    else:
        staff = Staff.objects.filter(
            Q(username__iexact=username) | Q(username__iexact=normalised)
        ).first()

    if staff is None or staff.is_active is not True:
        _delete_django_user(existing)
        return None, None

    delivery_email = (staff.email or '').strip()
    if not delivery_email:
        _delete_django_user(existing)
        return None, None

    # Email login must match the stored address (case-insensitive).
    if '@' in username and delivery_email.lower() != username.strip().lower():
        _delete_django_user(existing)
        return None, None

    return staff, delivery_email


def _ensure_user_exists(username, staff=None, delivery_email=None):
    """Provision a single user on-demand if they don't exist yet.
    Returns the User object or None. Email always comes from staff/DB, never invented.
    """
    if not username:
        return None

    normalised = _normalise_username(username)

    if normalised == TEST_USERNAME:
        user, _ = User.objects.get_or_create(
            username=TEST_USERNAME,
            defaults={'email': TEST_USER_EMAIL},
        )
        if user.email != TEST_USER_EMAIL:
            user.email = TEST_USER_EMAIL
            user.save(update_fields=['email'])
        user.set_unusable_password()
        user.save()
        UserProfile.objects.get_or_create(user=user, defaults={'role': 'loan_manager'})
        return user

    if delivery_email is None:
        return None

    staff_username = None
    if staff is not None:
        staff_username = (staff.username or '').strip() or normalised
    else:
        staff_username = normalised

    staff_username = staff_username.lower()

    user = User.objects.filter(username__iexact=staff_username).first()
    if user is None:
        user = User.objects.filter(email__iexact=delivery_email).first()

    if user is None:
        user = User.objects.create_user(username=staff_username, email=delivery_email)
    else:
        changed = False
        if user.email != delivery_email:
            user.email = delivery_email
            changed = True
        if user.username != staff_username:
            # Keep username stable if already set; only sync email to DB value.
            pass
        if changed:
            user.save(update_fields=['email'])

    return user


@api_view(['POST'])
@permission_classes([AllowAny])
def send_verification_code(request):
    username = request.data.get('username')
    try:
        staff, delivery_email = _resolve_staff(username)
        if not delivery_email:
            return Response(USER_DOES_NOT_EXIST, status=404)

        user = _ensure_user_exists(username, staff=staff, delivery_email=delivery_email)
        if user is None:
            return Response(USER_DOES_NOT_EXIST, status=404)

        if DEMO_LOGIN_CODE:
            code = DEMO_LOGIN_CODE
        elif user.username == TEST_USERNAME:
            code = TEST_USER_CODE
        else:
            code = get_random_string(length=6, allowed_chars='1234567890')

        EmailVerificationCode.objects.create(user=user, code=code)

        if not getattr(settings, 'EMAIL_ENABLED', True):
            # Console backend / local dual-run: code is not emailed.
            print(
                f'[auth] EMAIL_ENABLED=false — verification code for '
                f'{delivery_email}: {code}'
            )
            return Response({'message': 'Verification code sent.'})

        try:
            send_mail(
                subject='Your Verification Code',
                message=f'Your verification code is {code}',
                from_email=settings.EMAIL_HOST_USER or 'no-reply@example.com',
                recipient_list=[delivery_email],
                fail_silently=False,
            )
        except Exception as exc:
            print(f'[auth] Failed to send verification email to {delivery_email}: {exc}')
            return Response(
                {
                    'error': 'Unable to send verification email. Check SMTP settings '
                    '(EMAIL_HOST_USER / EMAIL_HOST_PASSWORD) or set EMAIL_ENABLED=false '
                    'for local console delivery.',
                },
                status=503,
            )
        return Response({'message': 'Verification code sent.'})
    except User.DoesNotExist:
        return Response(USER_DOES_NOT_EXIST, status=404)


@api_view(['POST'])
@permission_classes([AllowAny])
def verify_code(request):
    username = request.data.get('username')
    code = request.data.get('code')

    try:
        staff, delivery_email = _resolve_staff(username)
        if not delivery_email:
            return Response(USER_DOES_NOT_EXIST, status=404)

        user = _ensure_user_exists(username, staff=staff, delivery_email=delivery_email)
        if user is None:
            return Response(USER_DOES_NOT_EXIST, status=404)

        time_limit = timezone.now() - timedelta(minutes=10)

        verification = EmailVerificationCode.objects.filter(
            user=user, code=code, created_at__gte=time_limit
        ).first()

        if verification:
            EmailVerificationCode.objects.filter(user=user).delete()
            login(request, user)
            token, created = Token.objects.get_or_create(user=user)

            profile, created = UserProfile.objects.get_or_create(user=user)

            return Response({
                'message': 'Verification successful',
                'token': token.key,
                'username': user.username,
                'role': profile.role,
                'is_superuser': user.is_superuser,
                'is_loan_manager': profile.is_loan_manager
            })
        else:
            return Response({'error': 'Invalid or expired code'}, status=400)

    except User.DoesNotExist:
        return Response(USER_DOES_NOT_EXIST, status=404)




@api_view(['POST'])
@permission_classes([AllowAny])
def create_users(request):
    """Endpoint to trigger bulk user sync from loan data."""
    existing_users = sync_all_users()
    return Response({
        'message': 'Users synced successfully',
        'users': existing_users
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def list_employees(request):
    """Return list of usernames for the login dropdown. TEST_USER is always included alongside other users."""
    usernames = list(User.objects.filter(is_active=True).values_list('username', flat=True))
    if TEST_USERNAME not in usernames:
        usernames.append(TEST_USERNAME)
    return Response({'usernames': usernames})


@api_view(['POST'])
@permission_classes([AllowAny])
def signout(request):
    # Idempotent logout: safe when switching apps or when the token is already invalid.
    if request.user.is_authenticated:
        Token.objects.filter(user=request.user).delete()
        logout(request)
    return Response({'message': 'Signed out'})

@api_view(['GET'])
def get_user_profile(request):
    """Get current user's profile information"""
    try:
        profile = UserProfile.objects.get(user=request.user)
        return Response({
            'username': request.user.username,
            'email': request.user.email,
            'role': profile.role,
            'is_superuser': request.user.is_superuser,
            'is_loan_manager': profile.is_loan_manager,
            'created_at': profile.created_at,
            'updated_at': profile.updated_at
        })
    except UserProfile.DoesNotExist:
        # Create profile if it doesn't exist
        profile = UserProfile.objects.create(user=request.user)
        return Response({
            'username': request.user.username,
            'email': request.user.email,
            'role': profile.role,
            'is_superuser': request.user.is_superuser,
            'is_loan_manager': profile.is_loan_manager,
            'created_at': profile.created_at,
            'updated_at': profile.updated_at
        })