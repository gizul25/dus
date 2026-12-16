import os

import pytest
from pymongo import MongoClient

from .desk_issue import DeskIssueIntegration, DeskIssueService


@pytest.fixture
def test_setup():
    with MongoClient(os.environ['MONGODB_URL']) as mongo:
        mongo.drop_database('testdb')
        db = mongo['testdb']
        db.desks.insert_one({'_id': 'desk-1', 'name': 'Standing desk'})
        db.users.insert_many([
            {
                '_id': 'reporter-1',
                'first_name': 'Alice',
                'last_name': 'Smith',
                'role': 'user',
            },
            {
                '_id': 'admin-1',
                'first_name': 'Admin',
                'last_name': 'User',
                'role': 'admin',
            },
            {
                '_id': 'admin-2',
                'first_name': 'Second',
                'last_name': 'Admin',
                'role': 'admin',
            },
        ])
        integration = MockIntegration()
        yield db, integration, DeskIssueService(db, integration)


class MockIntegration(DeskIssueIntegration):
    def __init__(self):
        self.notifications = []

    async def notify_user(self, user_id: str, message: dict):
        self.notifications.append((user_id, message))


@pytest.mark.anyio
async def test_create_issue_notifies_admins_and_uses_reporter(test_setup):
    _db, integration, service = test_setup

    issue = await service.create_desk_issue(
        desk_id='desk-1',
        reporter_user_id='reporter-1',
        severity='user-reported',
        title='Desk is loose',
        description='The desk shakes when raised.',
    )

    assert issue['severity'] == 'user-reported'
    assert issue['reporter_user_id'] == 'reporter-1'
    assert issue['resolved_at'] is None
    assert issue['desk_name'] == 'Standing desk'
    assert issue['reporter_first_name'] == 'Alice'
    assert {user_id for user_id, _ in integration.notifications} == {
        'admin-1',
        'admin-2',
    }


@pytest.mark.anyio
async def test_issue_search_combines_filters_and_searches_reporter_names(test_setup):
    _db, _integration, service = test_setup
    issue = await service.create_desk_issue(
        desk_id='desk-1',
        reporter_user_id='reporter-1',
        severity='user-reported',
        title='Desk is "loose"',
        error_code=93,
    )

    results = service.get_desk_issues(
        query='title:"Desk is \\"loose\\"" first_name:alice',
        is_resolved=False,
    )
    reporter_results = service.get_desk_issues(query='reporter:smith')

    assert [result['id'] for result in results] == [issue['id']]
    assert [result['id'] for result in reporter_results] == [issue['id']]
    error_code_results = service.get_desk_issues(query='error_code:93')
    assert [result['id'] for result in error_code_results] == [issue['id']]


@pytest.mark.anyio
async def test_resolve_notifies_reporter_only_once(test_setup):
    db, integration, service = test_setup
    issue = await service.create_desk_issue(
        desk_id='desk-1',
        reporter_user_id='reporter-1',
        severity='user-reported',
        title='Desk issue',
    )
    integration.notifications.clear()

    resolved = await service.resolve_desk_issue(issue['id'])
    resolved_at = resolved['resolved_at']
    resolved_again = await service.resolve_desk_issue(issue['id'])

    assert resolved_at is not None
    assert resolved_again['resolved_at'] == resolved_at
    assert integration.notifications == [
        (
            'reporter-1',
            {
                'type': 'desk_issue_resolved',
                'desk_issue_id': issue['id'],
            },
        )
    ]
    assert db.desk_issues.count_documents({'resolved_at': {'$ne': None}}) == 1
