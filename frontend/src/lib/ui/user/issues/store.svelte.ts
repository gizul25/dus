import type { Issue, IssueCreateInput, IssueFilter } from './types';
import { issueApi } from './api';
import { MOCK_USERS, MOCK_DESKS, MOCK_CURRENT_USER_ID } from './mock';

class IssueStore {
	issues = $state<Issue[]>([]);
	loading = $state(false);
	error = $state('');

	users = $state(MOCK_USERS);
	desks = $state(MOCK_DESKS);
	currentUserId = $state(MOCK_CURRENT_USER_ID);

	filter = $state<IssueFilter>({
		deskId: null,
		reporterId: null,
		severity: null,
		state: 'all'
	});

	filtered = $derived.by(() => {
		return this.issues
			.filter((i) => {
				if (this.filter.deskId && i.desk_id !== this.filter.deskId) { 
					return false;
				}
				if (this.filter.reporterId === 'system') {
					if (i.reporter_user_id !== null) {
						return false;
					}
				} else if (this.filter.reporterId) {
					if (i.reporter_user_id !== this.filter.reporterId) {
						return false;
					}
				}
				if (this.filter.severity && i.severity !== this.filter.severity) {
					return false;
				}
				if (this.filter.state === 'open' && i.resolved_at !== null) {
					return false;
				}
				if (this.filter.state === 'resolved' && i.resolved_at === null) {
					return false
				}
				return true;
			})
			.sort(
				(a, b) =>
					new Date(b.created_at).getTime() - new Date(a.created_at).getTime()
			);
	});

	openCount = $derived(this.issues.filter((i) => i.resolved_at === null).length);
	resolvedCount = $derived(this.issues.filter((i) => i.resolved_at !== null).length);

	hasActiveFilter = $derived(
		this.filter.deskId !== null ||
			this.filter.reporterId !== null ||
			this.filter.severity !== null ||
			this.filter.state !== 'all'
	);

	deskName(id: string): string {
		return this.desks.find((d) => d.id === id)?.name ?? id;
	}

	userName(id: string | null): string {
		if (!id) {
			return 'System';
		}
		return this.users.find((u) => u.id === id)?.name ?? id;
	}

	async load(): Promise<void> {
		this.loading = true;
		this.error = '';
		try {
			this.issues = await issueApi.list();
		} catch (e) {
			this.error = e instanceof Error ? e.message : 'Failed to load issues';
		} finally {
			this.loading = false;
		}
	}

	async create(input: IssueCreateInput): Promise<Issue> {
		const issue = await issueApi.create(input);
		this.issues = [issue, ...this.issues];
		return issue;
	}

	async resolve(id: string): Promise<void> {
		const updated = await issueApi.resolve(id);
		this.issues = this.issues.map((i) => (i.id === id ? updated : i));
	}

	setFilter(patch: Partial<IssueFilter>): void {
		this.filter = { ...this.filter, ...patch };
	}

	clearFilter(): void {
		this.filter = { deskId: null, reporterId: null, severity: null, state: 'all' };
	}
}

export const issueStore = new IssueStore();