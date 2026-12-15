export type Severity = 'info' | 'warning' | 'error' | 'fatal' | 'user-reported';

export interface Issue {
	id: string;
	desk_id: string;
	desk_name: string | null;
	reporter_user_id: string | null;
	reporter_first_name: string | null;
	reporter_last_name: string | null;
	created_at: string;
	resolved_at: string | null;
	severity: Severity;
	error_code: number | null;
	title: string | null;
	description: string | null;
}

export interface IssueCreateInput {
	desk_id: string;
	title?: string | null;
	description?: string | null;
}

export interface IssueUpdateInput {
	desk_id?: string;
	severity?: Severity;
	error_code?: number | null;
	title?: string | null;
	description?: string | null;
}

export interface IssueFilter {
	deskId: string | null;
	reporterId: string | null;
	severity: Severity | null;
	state: 'all' | 'open' | 'resolved';
}

export interface DeskInfo {
	id: string;
	name: string;
}

export interface CurrentUser {
	id: string;
	role: 'user' | 'admin';
	first_name: string;
	last_name: string;
}