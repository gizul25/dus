import type { Issue, IssueCreateInput } from './types';

function mapIssue(raw: any): Issue {
	return {
		id: raw._id ?? raw.id,
		desk_id: raw.desk_id,
		desk_name: raw.desk_name ?? null,
		reporter_user_id: raw.reporter_user_id ?? null,
		reporter_first_name: raw.reporter_first_name ?? null,
		reporter_last_name: raw.reporter_last_name ?? null,
		created_at: raw.created_at,
		resolved_at: raw.resolved_at ?? null,
		severity: raw.severity,
		error_code: raw.error_code ?? null,
		title: raw.title ?? null,
		description: raw.description ?? null
	};
}

//real api

class ApiError extends Error {
	status: number;
	constructor(message: string, status: number) {
		super(message);
		this.status = status;
	}
}

async function request<T>(url: string, init?: RequestInit): Promise<T> {
	const res = await fetch(url, { credentials: 'include', ...init });
	if (res.status === 401) throw new ApiError('Not authenticated. Please log in.', 401);
	if (res.status === 403) {
		let detail = 'You do not have permission to perform this action.';
		try {
			const body = await res.json();
			if (body?.detail) {
				detail = body.detail;
			}
		} catch {}
		throw new ApiError(detail, 403);
	}
	if (!res.ok) {
		let detail = `Request failed (${res.status})`;
		try {
			const body = await res.json();
			if (body?.detail) {
				detail = body.detail;
			}
		} catch {}
		throw new ApiError(detail, res.status);
	}
	if (res.status === 204) {
		return undefined as T;
	}
	return res.json();
}

export const issueApi = {
	async list(): Promise<Issue[]> {
		const raw = await request<any[]>('/api/desk-issues/?limit=100');
		return raw.map(mapIssue);
	},

	async create(input: IssueCreateInput): Promise<Issue> {
		const raw = await request<any>('/api/desk-issues/', {
			method: 'POST',
			headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify({
				desk_id: input.desk_id,
				title: input.title ?? null,
				description: input.description ?? null
			})
		});
		return mapIssue(raw);
	},

	async resolve(id: string): Promise<Issue> {
		const raw = await request<any>(
			`/api/desk-issues/${encodeURIComponent(id)}/resolve`,
			{ method: 'POST' }
		);
		return mapIssue(raw);
	}
};

// Mock data for testing

/*const MOCK_USERS: Record<string, { first_name: string; last_name: string }> = {
	'test-user':  { first_name: 'Testing', last_name: 'User' },
	'admin-user': { first_name: 'Admino',  last_name: 'Pro'  },
	'jane-doe':   { first_name: 'Jane',    last_name: 'Doe'  }
};

const MOCK_DESKS: Record<string, string> = {
	'D-01': 'D-01',
	'D-02': 'D-02',
	'D-03': 'D-03',
	'D-04': 'D-04',
	'D-05': 'D-05',
	'D-06': 'D-06'
};

const MOCK_CURRENT_USER_ID = 'test-user';

function mockNowIso(): string {
	return new Date().toISOString();
}

function mockAgoIso(offsetMs: number): string {
	return new Date(Date.now() - offsetMs).toISOString();
}

function mockEnrich(raw: any): any {
	const reporter = raw.reporter_user_id ? MOCK_USERS[raw.reporter_user_id] : null;
	return {
		...raw,
		desk_name: MOCK_DESKS[raw.desk_id] ?? raw.desk_id,
		reporter_first_name: reporter?.first_name ?? null,
		reporter_last_name: reporter?.last_name ?? null
	};
}

let mockIssues: any[] = [
	{
		_id: 'issue-1',
		desk_id: 'D-01',
		reporter_user_id: 'admin-user',
		created_at: mockAgoIso(2 * 3_600_000),
		resolved_at: mockAgoIso(1 * 3_600_000),
		severity: 'error',
		error_code: 1,
		title: 'Height sensor out of range',
		description: 'Reported height exceeds configured maximum.'
	},
	{
		_id: 'issue-2',
		desk_id: 'D-03',
		reporter_user_id: 'test-user',
		created_at: mockAgoIso(5 * 3_600_000),
		resolved_at: null,
		severity: 'warning',
		error_code: null,
		title: 'Temperature spike detected',
		description: 'Temperature reading 27.5 °C is above typical range.'
	},
	{
		_id: 'issue-3',
		desk_id: 'D-05',
		reporter_user_id: null,
		created_at: mockAgoIso(8 * 3_600_000),
		resolved_at: null,
		severity: 'error',
		error_code: 104,
		title: 'Connection lost',
		description: 'Desk controller reported no heartbeat for 5 minutes.'
	},
	{
		_id: 'issue-4',
		desk_id: 'D-02',
		reporter_user_id: 'test-user',
		created_at: mockAgoIso(24 * 3_600_000),
		resolved_at: mockAgoIso(20 * 3_600_000),
		severity: 'user-reported',
		error_code: null,
		title: 'Screen flickers',
		description: 'Control panel screen flickers when height is adjusted.'
	},
	{
		_id: 'issue-5',
		desk_id: 'D-01',
		reporter_user_id: null,
		created_at: mockAgoIso(48 * 3_600_000),
		resolved_at: mockAgoIso(36 * 3_600_000),
		severity: 'info',
		error_code: 3,
		title: 'Firmware update available',
		description: 'Version 2.4.0 available.'
	},
	{
		_id: 'issue-6',
		desk_id: 'D-04',
		reporter_user_id: 'admin-user',
		created_at: mockAgoIso(72 * 3_600_000),
		resolved_at: mockAgoIso(60 * 3_600_000),
		severity: 'fatal',
		error_code: 2,
		title: 'Motor controller failure',
		description: 'Desk unable to move. Motor controller returned fault.'
	},
	{
		_id: 'issue-7',
		desk_id: 'D-06',
		reporter_user_id: null,
		created_at: mockAgoIso(96 * 3_600_000),
		resolved_at: null,
		severity: 'warning',
		error_code: 21,
		title: 'Calibration drift detected',
		description: 'Height readings differ from last calibration by 1.2 cm.'
	},
	{
		_id: 'issue-8',
		desk_id: 'D-03',
		reporter_user_id: 'test-user',
		created_at: mockAgoIso(120 * 3_600_000),
		resolved_at: null,
		severity: 'error',
		error_code: 5,
		title: 'Height reading inconsistent',
		description: 'Sensor reports two different values within 100ms.'
	}
];

export const issueApi = {
	async list(): Promise<Issue[]> {
		return mockIssues
			.slice()
			.sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime())
			.map((raw) => mapIssue(mockEnrich(raw)));
	},

	async create(input: IssueCreateInput): Promise<Issue> {
		const raw = {
			_id: `issue-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
			desk_id: input.desk_id,
			reporter_user_id: MOCK_CURRENT_USER_ID,
			created_at: mockNowIso(),
			resolved_at: null,
			severity: 'user-reported',
			error_code: null,
			title: input.title ?? null,
			description: input.description ?? null
		};
		mockIssues = [raw, ...mockIssues];
		return mapIssue(mockEnrich(raw));
	},

	async resolve(id: string): Promise<Issue> {
		const idx = mockIssues.findIndex((i) => i._id === id);
		if (idx === -1) throw new Error(`Issue ${id} not found`);
		const updated = { ...mockIssues[idx], resolved_at: mockNowIso() };
		mockIssues = mockIssues.map((i) => (i._id === id ? updated : i));
		return mapIssue(mockEnrich(updated));
	}
};

export const MOCK_CURRENT_USER = {
 	id: 'test-user',
 	role: 'user' as const,
 	first_name: 'Testing',
 	last_name: 'User'
  };*/
