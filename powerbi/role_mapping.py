"""Map authenticated application users to Power BI RLS role names."""

from django.contrib.auth.models import User

from loans.models import Staff

# Must match Power BI Desktop → Modeling → Manage Roles
POWERBI_RLS_ROLES = frozenset({
    'General Manager',
    'Regional Manager',
    'Branch Manager',
})

DEFAULT_SUPERUSER_POWERBI_ROLE = 'General Manager'


def resolve_user_email(user: User) -> str:
    email = (user.email or '').strip()
    if email:
        return email
    username = (user.username or '').strip()
    if '@' in username:
        return username.lower()
    return f'{username.lower()}@mazao.demo'


def resolve_powerbi_role(user: User) -> str | None:
    """
    Resolve the Power BI RLS role for a user.

    Roles are never taken from the client — only from staff records or
    superuser fallback. Returns None when no mappable role exists.
    """
    staff = (
        Staff.objects.filter(is_active=True)
        .select_related('role')
        .filter(email__iexact=resolve_user_email(user))
        .first()
    )

    if staff and staff.role and staff.role.role_name in POWERBI_RLS_ROLES:
        return staff.role.role_name

    # Username fallback when staff.email is not populated
    if not staff:
        staff = (
            Staff.objects.filter(is_active=True)
            .select_related('role')
            .filter(username__iexact=user.username)
            .first()
        )
        if staff and staff.role and staff.role.role_name in POWERBI_RLS_ROLES:
            return staff.role.role_name

    if user.is_superuser:
        return DEFAULT_SUPERUSER_POWERBI_ROLE

    return None
