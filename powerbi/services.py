"""Power BI embed token generation with dynamic RLS effective identity."""

from __future__ import annotations

import logging
from dataclasses import dataclass

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

POWERBI_SCOPE = 'https://analysis.windows.net/powerbi/api/.default'
AZURE_TOKEN_URL = 'https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/token'
GENERATE_TOKEN_URL = 'https://api.powerbi.com/v1.0/myorg/GenerateToken'
REPORT_IN_GROUP_URL = (
    'https://api.powerbi.com/v1.0/myorg/groups/{workspace_id}/reports/{report_id}'
)


class PowerBIConfigurationError(Exception):
    """Raised when required Power BI settings are missing."""


class PowerBITokenError(Exception):
    """Raised when Azure or Power BI token generation fails."""


@dataclass(frozen=True)
class PowerBISettings:
    tenant_id: str
    client_id: str
    client_secret: str
    workspace_id: str
    report_id: str
    dataset_id: str

    @classmethod
    def from_django_settings(cls) -> 'PowerBISettings':
        values = {
            'tenant_id': getattr(settings, 'POWERBI_TENANT_ID', ''),
            'client_id': getattr(settings, 'POWERBI_CLIENT_ID', ''),
            'client_secret': getattr(settings, 'POWERBI_CLIENT_SECRET', ''),
            'workspace_id': getattr(settings, 'POWERBI_WORKSPACE_ID', ''),
            'report_id': getattr(settings, 'POWERBI_REPORT_ID', ''),
            'dataset_id': getattr(settings, 'POWERBI_DATASET_ID', ''),
        }
        missing = [key for key, value in values.items() if not str(value).strip()]
        if missing:
            raise PowerBIConfigurationError(
                f'Missing Power BI configuration: {", ".join(missing)}'
            )
        return cls(**{key: str(value).strip() for key, value in values.items()})


def _get_azure_access_token(config: PowerBISettings) -> str:
    response = requests.post(
        AZURE_TOKEN_URL.format(tenant_id=config.tenant_id),
        data={
            'grant_type': 'client_credentials',
            'client_id': config.client_id,
            'client_secret': config.client_secret,
            'scope': POWERBI_SCOPE,
        },
        timeout=30,
    )
    if not response.ok:
        logger.error(
            'Azure AD token request failed: status=%s body=%s',
            response.status_code,
            response.text,
        )
        raise PowerBITokenError('Failed to obtain Azure AD access token for Power BI.')

    payload = response.json()
    token = payload.get('access_token')
    if not token:
        raise PowerBITokenError('Azure AD response did not include an access token.')
    return token


def _get_report_embed_url(config: PowerBISettings, azure_token: str) -> str:
    response = requests.get(
        REPORT_IN_GROUP_URL.format(
            workspace_id=config.workspace_id,
            report_id=config.report_id,
        ),
        headers={'Authorization': f'Bearer {azure_token}'},
        timeout=30,
    )
    if response.ok:
        embed_url = response.json().get('embedUrl')
        if embed_url:
            return embed_url

    logger.warning(
        'Could not fetch embedUrl from Power BI API (status=%s). Using constructed URL.',
        response.status_code,
    )
    return (
        f'https://app.powerbi.com/reportEmbed'
        f'?reportId={config.report_id}&groupId={config.workspace_id}'
    )


def generate_embed_token(*, user_email: str, powerbi_role: str) -> dict:
    """
    Generate a Power BI embed token with effective identity for dynamic RLS.

    Returns dict with embedToken, embedUrl, and reportId for the frontend.
    """
    config = PowerBISettings.from_django_settings()

    logger.info('Generating Power BI token')
    logger.info('User: %s', user_email)
    logger.info('Role: %s', powerbi_role)
    logger.info('Report: %s', config.report_id)
    logger.info('Dataset: %s', config.dataset_id)

    azure_token = _get_azure_access_token(config)

    body = {
        'accessLevel': 'View',
        'reports': [{'id': config.report_id}],
        'datasets': [{'id': config.dataset_id}],
        'identities': [
            {
                'username': user_email,
                'roles': [powerbi_role],
                'datasets': [config.dataset_id],
            }
        ],
    }

    response = requests.post(
        GENERATE_TOKEN_URL,
        headers={
            'Authorization': f'Bearer {azure_token}',
            'Content-Type': 'application/json',
        },
        json=body,
        timeout=30,
    )

    if not response.ok:
        logger.error(
            'Power BI GenerateToken failed: status=%s body=%s',
            response.status_code,
            response.text,
        )
        raise PowerBITokenError('Power BI embed token generation failed.')

    token_payload = response.json()
    embed_token = token_payload.get('token')
    if not embed_token:
        raise PowerBITokenError('Power BI response did not include an embed token.')

    embed_url = _get_report_embed_url(config, azure_token)

    logger.info('Power BI token generated successfully for user=%s role=%s', user_email, powerbi_role)

    return {
        'embedToken': embed_token,
        'embedUrl': embed_url,
        'reportId': config.report_id,
    }
