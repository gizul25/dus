import re
import shlex
import uuid
from datetime import datetime, timezone
from typing import Literal

from fastapi import HTTPException, status
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field
from pymongo.database import Database

DeskIssueSeverity = Literal['info', 'warning', 'error', 'fatal', 'user-reported']


class DeskIssue(BaseModel):
    id: str = Field(alias='_id')
    desk_id: str
    reporter_user_id: str | None = None
    created_at: datetime
    resolved_at: datetime | None = None
    severity: DeskIssueSeverity
    error_code: int | None = None
    title: str | None = None
    description: str | None = None


class DeskIssueRead(DeskIssue):
    reporter_first_name: str | None = None
    reporter_last_name: str | None = None
    desk_name: str | None = None


class DeskIssueIntegration:
    async def notify_user(self, user_id: str, message: dict):
        raise NotImplementedError


class DeskIssueService:
    def __init__(self, db: Database, integration: DeskIssueIntegration):
        self.db = db
        self.integration = integration

    def get_desk_issue(self, issue_id: str):
        issue = self.db.desk_issues.find_one({'_id': issue_id})
        if issue is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f'Desk issue with ID {issue_id} not found',
            )
        return self._enrich_issues([issue])[0]

    def get_desk_issues(
        self,
        query: str | None = None,
        offset: int = 0,
        limit: int = 100,
        is_resolved: bool | None = None,
    ):
        filters = []
        if query:
            filters.extend(self._parse_query(query))
        if is_resolved is True:
            filters.append({'resolved_at': {'$ne': None, '$exists': True}})
        elif is_resolved is False:
            filters.append({
                '$or': [
                    {'resolved_at': None},
                    {'resolved_at': {'$exists': False}},
                ]
            })

        mongo_query = {'$and': filters} if filters else {}
        issues = list(
            self.db.desk_issues.find(mongo_query)
            .sort('created_at', -1)
            .skip(offset)
            .limit(limit)
        )
        return self._enrich_issues(issues)

    async def create_desk_issue(
        self,
        desk_id: str,
        reporter_user_id: str | None,
        severity: DeskIssueSeverity,
        error_code: int | None = None,
        title: str | None = None,
        description: str | None = None,
    ):
        self._validate_desk(desk_id)
        if reporter_user_id is not None:
            reporter = self.db.users.find_one({'_id': reporter_user_id})
            if reporter is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f'User with ID {reporter_user_id} not found',
                )

        issue = DeskIssue(
            _id=str(uuid.uuid4()),
            desk_id=desk_id,
            reporter_user_id=reporter_user_id,
            created_at=datetime.now(timezone.utc),
            resolved_at=None,
            severity=severity,
            error_code=error_code,
            title=title,
            description=description,
        )
        issue_data = issue.model_dump(by_alias=True)
        self.db.desk_issues.insert_one(issue_data)

        for admin in self.db.users.find({'role': 'admin'}, {'_id': 1}):
            await self.integration.notify_user(
                str(admin['_id']),
                {
                    'type': 'desk_issue_created',
                    'desk_issue_id': issue.id,
                },
            )

        return self._enrich_issues([issue_data])[0]

    def update_desk_issue(self, issue_id: str, changes: dict):
        self.get_desk_issue(issue_id)

        if 'desk_id' in changes and changes['desk_id'] is not None:
            self._validate_desk(changes['desk_id'])

        self.db.desk_issues.update_one(
            {'_id': issue_id},
            {'$set': jsonable_encoder(changes)},
        )
        return self.get_desk_issue(issue_id)

    async def resolve_desk_issue(self, issue_id: str):
        issue = self.db.desk_issues.find_one({'_id': issue_id})
        if issue is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f'Desk issue with ID {issue_id} not found',
            )
        if issue.get('resolved_at') is not None:
            return self._enrich_issues([issue])[0]

        resolved_at = datetime.now(timezone.utc)
        update_result = self.db.desk_issues.update_one(
            {
                '_id': issue_id,
                '$or': [
                    {'resolved_at': None},
                    {'resolved_at': {'$exists': False}},
                ],
            },
            {'$set': {'resolved_at': resolved_at}},
        )
        resolved_issue = self.db.desk_issues.find_one({'_id': issue_id})
        if resolved_issue is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f'Desk issue with ID {issue_id} not found',
            )

        if update_result.modified_count > 0:
            reporter_user_id = issue.get('reporter_user_id')
            if reporter_user_id is not None:
                await self.integration.notify_user(
                    reporter_user_id,
                    {
                        'type': 'desk_issue_resolved',
                        'desk_issue_id': issue_id,
                    },
                )

        return self._enrich_issues([resolved_issue])[0]

    def _validate_desk(self, desk_id: str):
        if self.db.desks.find_one({'_id': desk_id}) is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f'Desk with ID {desk_id} not found',
            )

    def _parse_query(self, query: str):
        try:
            terms = shlex.split(query)
        except ValueError as error:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f'Invalid issue search query: {error}',
            ) from error

        filters = []
        for term in terms:
            if ':' in term:
                field, value = term.split(':', 1)
                if not value:
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                        detail='Issue search filters must include a value',
                    )
                filters.append(self._field_filter(field, value))
            else:
                filters.append(self._free_text_filter(term))
        return filters

    def _field_filter(self, field: str, value: str):
        if field in ('title', 'description'):
            return {field: {'$regex': re.escape(value), '$options': 'i'}}
        if field == 'error_code':
            return {'error_code': self._error_code_filter(value)}
        if field in ('reporter', 'first_name', 'last_name'):
            return self._reporter_filter(field, value)
        if field == 'desk_id':
            return {'desk_id': {'$regex': re.escape(value), '$options': 'i'}}

        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f'Unsupported issue search field: {field}',
        )

    def _free_text_filter(self, value: str):
        text_match = {
            '$or': [
                {'title': {'$regex': re.escape(value), '$options': 'i'}},
                {'description': {'$regex': re.escape(value), '$options': 'i'}},
                {'desk_id': {'$regex': re.escape(value), '$options': 'i'}},
                {'error_code': self._error_code_filter(value)},
            ]
        }
        return {
            '$or': [
                text_match,
                self._reporter_filter('reporter', value),
            ]
        }

    def _error_code_filter(self, value: str):
        try:
            return int(value)
        except ValueError:
            return {'$in': []}

    def _reporter_filter(self, field: str, value: str):
        regex = {'$regex': re.escape(value), '$options': 'i'}
        if field == 'reporter':
            user_query = {
                '$or': [
                    {'_id': regex},
                    {'first_name': regex},
                    {'last_name': regex},
                ]
            }
        else:
            user_query = {field: regex}

        reporter_ids = [
            str(user['_id'])
            for user in self.db.users.find(user_query, {'_id': 1})
        ]
        return {'reporter_user_id': {'$in': reporter_ids}}

    def _enrich_issues(self, issues: list[dict]):
        reporter_ids = {
            issue['reporter_user_id']
            for issue in issues
            if issue.get('reporter_user_id') is not None
        }
        desk_ids = {issue['desk_id'] for issue in issues}

        reporters = {
            str(user['_id']): user
            for user in self.db.users.find(
                {'_id': {'$in': list(reporter_ids)}},
                {'first_name': 1, 'last_name': 1},
            )
        }
        desks = {
            str(desk['_id']): desk
            for desk in self.db.desks.find(
                {'_id': {'$in': list(desk_ids)}},
                {'name': 1},
            )
        }

        result = []
        for issue in issues:
            reporter = reporters.get(issue.get('reporter_user_id'), {})
            desk = desks.get(issue['desk_id'], {})
            result.append({
                **issue,
                'reporter_first_name': reporter.get('first_name'),
                'reporter_last_name': reporter.get('last_name'),
                'desk_name': desk.get('name'),
            })
        return result
