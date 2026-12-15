import type { Issue, UserInfo, DeskInfo } from './types';

export const MOCK_CURRENT_USER_ID = 'test-user';

export const MOCK_USERS: UserInfo[] = [
	{ id: 'test-user', name: 'Testing User' },
	{ id: 'admin-user', name: 'Admino Pro' },
	{ id: 'jane-doe', name: 'Jane Doe' }
];

export const MOCK_DESKS: DeskInfo[] = [
	{ id: 'D-01', name: 'D-01' },
	{ id: 'D-02', name: 'D-02' },
	{ id: 'D-03', name: 'D-03' },
	{ id: 'D-04', name: 'D-04' },
	{ id: 'D-05', name: 'D-05' },
	{ id: 'D-06', name: 'D-06' }
];

export function createMockIssues(): Issue[] {
	const now = Date.now();
	const hour = 3_600_000;
	const day = 24 * hour;
	const iso = (ms: number) => new Date(ms).toISOString();

	return [
		{
			id: 'issue-1',
			desk_id: 'D-01',
			reporter_user_id: 'admin-user',
			created_at: iso(now - 2 * hour),
			resolved_at: iso(now - 1 * hour),
			severity: 'error',
			error_code: 'E001',
			title: 'Height sensor out of range',
			description: 'Reported height exceeds configured maximum.'
		},
		{
			id: 'issue-2',
			desk_id: 'D-03',
			reporter_user_id: 'test-user',
			created_at: iso(now - 5 * hour),
			resolved_at: null,
			severity: 'warning',
			error_code: null,
			title: 'Temperature spike detected',
			description: 'Temperature reading 27.5 °C is above typical range.'
		},
		{
			id: 'issue-3',
			desk_id: 'D-05',
			reporter_user_id: null,
			created_at: iso(now - 8 * hour),
			resolved_at: null,
			severity: 'error',
			error_code: 'E104',
			title: 'Connection lost',
			description: 'Desk controller reported no heartbeat for 5 minutes.'
		},
		{
			id: 'issue-4',
			desk_id: 'D-02',
			reporter_user_id: 'test-user',
			created_at: iso(now - 1 * day),
			resolved_at: iso(now - 20 * hour),
			severity: 'user-reported',
			error_code: null,
			title: 'Screen flickers',
			description: 'Control panel screen flickers when height is adjusted.'
		},
		{
			id: 'issue-5',
			desk_id: 'D-01',
			reporter_user_id: null,
			created_at: iso(now - 2 * day),
			resolved_at: iso(now - 1.5 * day),
			severity: 'info',
			error_code: 'I003',
			title: 'Firmware update available',
			description: 'Version 2.4.0 available.'
		},
		{
			id: 'issue-6',
			desk_id: 'D-04',
			reporter_user_id: 'admin-user',
			created_at: iso(now - 3 * day),
			resolved_at: iso(now - 2.5 * day),
			severity: 'fatal',
			error_code: 'F002',
			title: 'Motor controller failure',
			description: 'Desk unable to move. Motor controller returned fault.'
		},
		{
			id: 'issue-7',
			desk_id: 'D-06',
			reporter_user_id: null,
			created_at: iso(now - 4 * day),
			resolved_at: null,
			severity: 'warning',
			error_code: 'W021',
			title: 'Calibration drift detected',
			description: 'Height readings differ from last calibration by 1.2 cm.'
		},
		{
			id: 'issue-8',
			desk_id: 'D-03',
			reporter_user_id: 'test-user',
			created_at: iso(now - 5 * day),
			resolved_at: null,
			severity: 'error',
			error_code: 'E005',
			title: 'Height reading inconsistent',
			description: 'Sensor reports two different values within 100ms.'
		}
	];
}