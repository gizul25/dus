export type Severity = 'info' | 'warning' | 'error' | 'fatal' | 'user-reported';

export interface Issue {
	id: string;
	desk_id: string;
	reporter_user_id: string | null;
	created_at: string;
	resolved_at: string | null;
	severity: Severity;
	error_code: string | null;
	title: string | null;
	description: string | null;
}

export interface IssueCreateInput {
	desk_id: string;
	reporter_user_id: string | null;
	severity: Severity;
	error_code?: string | null;
	title?: string | null;
	description?: string | null;
}

export interface IssueFilter {
	deskId: string | null;
	reporterId: string | null;
	severity: Severity | null;
	state: 'all' | 'open' | 'resolved';
}

export interface UserInfo {
	id: string;
	name: string;
}

export interface DeskInfo {
	id: string;
	name: string;
}