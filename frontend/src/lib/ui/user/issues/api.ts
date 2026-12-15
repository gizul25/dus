import type { Issue, IssueCreateInput } from './types';
import { createMockIssues } from './mock';

let mockIssues: Issue[] = createMockIssues();

/* if backend is finished
export const issueApi = {
	async list(): Promise<Issue[]> {
		const res = await fetch('/api/issues', { credentials: 'include' });
		if (!res.ok) {
			throw new Error('Failed to load issues');
		}
		return res.json();
	},

	async create(input: IssueCreateInput): Promise<Issue> {
		const res = await fetch('/api/issues', {
			method: 'POST',
			credentials: 'include',
			headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify(input)
		});
		if (!res.ok) {
			throw new Error('Failed to create issue');
		}
		return res.json();
	},

	async resolve(id: string): Promise<Issue> {
		const res = await fetch(`/api/issues/${id}/resolve`, {
			method: 'PATCH',
			credentials: 'include'
		});
		if (!res.ok) {
			throw new Error('Failed to resolve issue');
		}
		return res.json();
	}
};
*/

export const issueApi = {
	async list(): Promise<Issue[]> {
		return mockIssues.slice();
	},

	async create(input: IssueCreateInput): Promise<Issue> {
		const now = new Date().toISOString();
		const issue: Issue = {
			id: `issue-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
			desk_id: input.desk_id,
			reporter_user_id: input.reporter_user_id,
			created_at: now,
			resolved_at: null,
			severity: input.severity,
			error_code: input.error_code ?? null,
			title: input.title ?? null,
			description: input.description ?? null
		};
		mockIssues = [issue, ...mockIssues];
		return issue;
	},

	async resolve(id: string): Promise<Issue> {
		const idx = mockIssues.findIndex((i) => i.id === id);
		if (idx === -1) {
			throw new Error(`Issue ${id} not found`);
		}
		const updated: Issue = { ...mockIssues[idx], resolved_at: new Date().toISOString() };
		mockIssues = mockIssues.map((i) => (i.id === id ? updated : i));
		return updated;
	}
};