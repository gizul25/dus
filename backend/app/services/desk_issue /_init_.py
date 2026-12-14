import json
import logging
import os
from typing import Annotated
from urllib.parse import quote

import httpx
from fastapi import APIRouter, Body, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel
from fastapi.encoders import jsonable_encoder

from ...dependencies import get_current_user
from .desk_issue import (
    DeskIssueIntegration,
    DeskIssueRead,
    DeskIssueService,
    DeskIssueSeverity,
)

logger = logging.getLogger(__name__)


class DeskIssueIntegrationReal(DeskIssueIntegration):
    def __init__(self, app):
        self.app = app

    async def notify_user(self, user_id: str, message: dict):
        response = await self.app.desk_issue_http_client.post(
            f'{self.app.websocket_service_url}/multicast/{quote(user_id, safe="")}',
            json=json.dumps(message),
        )
        if response.status_code == status.HTTP_404_NOT_FOUND:
            logger.info('No active WebSocket connection for user %s', user_id)
            return
        response.raise_for_status()


class DeskIssueCreate(BaseModel):
    desk_id: str
    title: str | None = None
    description: str | None = None


class DeskIssueUpdate(BaseModel):
    desk_id: str | None = None
    severity: DeskIssueSeverity | None = None
    error_code: int | None = None
    title: str | None = None
    description: str | None = None


router = APIRouter(
    prefix='/desk-issues',
    tags=['desk issues'],
    responses={404: {'description': 'Not found'}},
)


def get_desk_issue_service(request: Request):
    service = getattr(request.app, 'desk_issue_service', None)
    if service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail='Desk issue service is not initialized',
        )
    return service


def _is_admin(request: Request, current_user: dict):
    return (
        current_user.get('role') == 'admin'
        and request.state.login_mode == 'admin'
    )


@router.get('/', response_model=list[DeskIssueRead])
def get_desk_issues(
    request: Request,
    query: str | None = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
    is_resolved: bool | None = None,
    current_user: dict = Depends(get_current_user),
    service: DeskIssueService = Depends(get_desk_issue_service),
):
    return service.get_desk_issues(query, offset, limit, is_resolved)


@router.get('/{issue_id}', response_model=DeskIssueRead)
def get_desk_issue(
    issue_id: str,
    service: DeskIssueService = Depends(get_desk_issue_service),
    current_user: dict = Depends(get_current_user),
):
    return service.get_desk_issue(issue_id)


@router.post(
    '/',
    status_code=status.HTTP_201_CREATED,
    response_model=DeskIssueRead,
)
async def create_desk_issue(
    issue: Annotated[DeskIssueCreate, Body(...)],
    current_user: dict = Depends(get_current_user),
    service: DeskIssueService = Depends(get_desk_issue_service),
):
    return await service.create_desk_issue(
        desk_id=issue.desk_id,
        reporter_user_id=str(current_user['_id']),
        severity='user-reported',
        title=issue.title,
        description=issue.description,
    )


@router.put('/{issue_id}', response_model=DeskIssueRead)
def update_desk_issue(
    issue_id: str,
    request: Request,
    issue: Annotated[DeskIssueUpdate, Body(...)],
    current_user: dict = Depends(get_current_user),
    service: DeskIssueService = Depends(get_desk_issue_service),
):
    existing_issue = service.get_desk_issue(issue_id)
    is_admin = _is_admin(request, current_user)
    is_reporter = existing_issue['reporter_user_id'] == str(current_user['_id'])
    if not is_admin and not is_reporter:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Only the reporter or an admin can edit this issue',
        )

    changes = jsonable_encoder(issue, exclude_unset=True)
    if not changes:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail='At least one issue field must be provided',
        )
    if 'desk_id' in changes and changes['desk_id'] is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail='desk_id cannot be null',
        )
    if 'severity' in changes and changes['severity'] is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail='severity cannot be null',
        )
    if not is_admin and set(changes) - {'title', 'description'}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Reporters can only edit the issue title and description',
        )
    return service.update_desk_issue(issue_id, changes)


@router.post('/{issue_id}/resolve', response_model=DeskIssueRead)
async def resolve_desk_issue(
    issue_id: str,
    request: Request,
    current_user: dict = Depends(get_current_user),
    service: DeskIssueService = Depends(get_desk_issue_service),
):
    issue = service.get_desk_issue(issue_id)
    is_admin = _is_admin(request, current_user)
    is_reporter = issue['reporter_user_id'] == str(current_user['_id'])
    if not is_admin and not is_reporter:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Only the reporter or an admin can resolve this issue',
        )
    return await service.resolve_desk_issue(issue_id)


async def lifespan_start(app):
    app.websocket_service_url = os.environ['WEBSOCKET_SERVICE_URL'].rstrip('/')
    app.desk_issue_http_client = httpx.AsyncClient(timeout=3)
    app.db.desk_issues.create_index([('created_at', -1)])
    app.db.desk_issues.create_index('desk_id')
    app.db.desk_issues.create_index('reporter_user_id')
    app.desk_issue_service = DeskIssueService(
        app.db,
        DeskIssueIntegrationReal(app),
    )


async def lifespan_stop(app):
    app.desk_issue_service = None
    await app.desk_issue_http_client.aclose()
    app.desk_issue_http_client = None
