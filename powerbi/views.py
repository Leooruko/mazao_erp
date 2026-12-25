import logging

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .role_mapping import resolve_powerbi_role, resolve_user_email
from .services import PowerBIConfigurationError, PowerBITokenError, generate_embed_token

logger = logging.getLogger(__name__)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def embed_token(request):
    """
    Return a Power BI embed token for the authenticated user.

    Username and RLS roles are resolved server-side only — never from the
    request body or query string.
    """
    user = request.user
    user_email = resolve_user_email(user)
    powerbi_role = resolve_powerbi_role(user)

    if not user_email:
        logger.warning('Power BI embed token denied: user %s has no email', user.pk)
        return Response(
            {'error': 'Authenticated user has no email address for Power BI RLS.'},
            status=400,
        )

    if not powerbi_role:
        logger.warning(
            'Power BI embed token denied: no RLS role for user=%s email=%s',
            user.username,
            user_email,
        )
        return Response(
            {
                'error': (
                    'No Power BI role is configured for this user. '
                    'Contact an administrator.'
                ),
            },
            status=403,
        )

    try:
        payload = generate_embed_token(user_email=user_email, powerbi_role=powerbi_role)
    except PowerBIConfigurationError as exc:
        logger.error('Power BI configuration error: %s', exc)
        return Response(
            {'error': 'Power BI embedding is not configured on the server.'},
            status=503,
        )
    except PowerBITokenError as exc:
        logger.error('Power BI token generation failed for user=%s: %s', user_email, exc)
        return Response(
            {'error': 'Failed to generate Power BI embed token. Please try again later.'},
            status=502,
        )
    except Exception:
        logger.exception('Unexpected error generating Power BI embed token for user=%s', user_email)
        return Response(
            {'error': 'An unexpected error occurred while generating the embed token.'},
            status=500,
        )

    return Response(payload)
