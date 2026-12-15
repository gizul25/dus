import type { Issue, IssueCreateInput, IssueFilter, DeskInfo, CurrentUser } from './types';
import { issueApi } from './api';

class IssueStore {
	issues = $state<Issue[]>([]);
	loading = $state(false);
	error = $state('');

	desks = $state<DeskInfo[]>([]);
	currentUser = $state<CurrentUser | null>(null);

	filter = $state<IssueFilter>({
		deskId: null,
		reporterId: null,
		severity: null,
		state: 'all'
	});

	reporterOptions = $derived.by(() => {
		const seen = new Map<string, { id: string; name: string }>();
		for (const issue of this.issues) {
			if (!issue.reporter_user_id) {
				continue;
			}
			if (seen.has(issue.reporter_user_id)) {
				continue;
			}
			const name = [issue.reporter_first_name, issue.reporter_last_name]
				.filter(Boolean)
				.join(' ')
				.trim();
			seen.set(issue.reporter_user_id, {
				id: issue.reporter_user_id,
				name: name || issue.reporter_user_id
			});
		}
		return Array.from(seen.values()).sort((a, b) => a.name.localeCompare(b.name));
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
					return false;
				}
				return true;
			})
			.sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime());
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

	reporterDisplay(issue: Issue): string {
		if (issue.reporter_user_id === null) {
			return 'System';
		}
		const name = [issue.reporter_first_name, issue.reporter_last_name]
			.filter(Boolean)
			.join(' ')
			.trim();
		return name || issue.reporter_user_id;
	}

	deskDisplay(issue: Issue): string {
		return issue.desk_name ?? issue.desk_id;
	}

	canResolve(issue: Issue): boolean {
		if (!this.currentUser) {
			return false;
		}
		if (this.currentUser.role === 'admin') {
			return true;
		}
		return issue.reporter_user_id === this.currentUser.id;
	}

	async load(): Promise<void> {
		this.loading = true;
		this.error = '';
		try {
			const [issues] = await Promise.all([
				issueApi.list(),
				this.loadCurrentUser(),
				this.loadDesks()
			]);
			this.issues = issues;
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

	private async loadCurrentUser(): Promise<void> {
		try {
			const res = await fetch('/api/user/me', { credentials: 'include' });
			if (res.ok) {
				const data = await res.json();
				this.currentUser = {
					id: data.id,
					role: data.role,
					first_name: data.first_name,
					last_name: data.last_name
				};
			}
		} catch {
		}
	}

	private async loadDesks(): Promise<void> {
		this.desks = [
			{ id: 'D-01', name: 'D-01' },
			{ id: 'D-02', name: 'D-02' },
			{ id: 'D-03', name: 'D-03' },
			{ id: 'D-04', name: 'D-04' },
			{ id: 'D-05', name: 'D-05' },
			{ id: 'D-06', name: 'D-06' }
		];
	}

	/*private async loadDesks(): Promise<void> {
		try {
			const res = await fetch('/api/infoboard/desks', { credentials: 'include' });
			if (res.ok) {
				const data = await res.json();
				this.desks = (data as any[])
					.map((d) => ({ id: d.id, name: d.name ?? d.id }))
					.sort((a, b) => a.name.localeCompare(b.name));
			}
		} catch {
		}
	}*/
}

export const issueStore = new IssueStore();