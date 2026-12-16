import type { Floor, Desk, Chairs } from '../types';

class ApiError extends Error {
	status: number;
	constructor(message: string, status: number) {
		super(message);
		this.status = status;
	}
}

async function request<T>(url: string, init?: RequestInit): Promise<T> {
	const res = await fetch(url, { credentials: 'include', ...init });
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
	return res.json();
}

const EMPTY_CHAIRS: Chairs = { n: 0, e: 0, s: 0, w: 0 };

function mapDesk(raw: any): Desk {
	const chairs: Chairs = raw.chairs
		? {
				n: raw.chairs.n ?? 0,
				e: raw.chairs.e ?? 0,
				s: raw.chairs.s ?? 0,
				w: raw.chairs.w ?? 0
			}
		: EMPTY_CHAIRS;
	return {
		id: raw.id,
		name: raw.name,
		px: raw.px,
		py: raw.py,
		pw: raw.pw,
		ph: raw.ph,
		rotation: raw.rotation,
		online: raw.online,
		occupied: raw.occupied,
		occupied_by_user_id: raw.occupied_by_user_id ?? null,
		occupied_by_user_name: raw.occupied_by_user_name ?? null,
		occupied_since: raw.occupied_since ?? null,
		temperature: raw.temperature,
		light: raw.light,
		humidity: raw.humidity,
		errorsWeek: raw.errors,
		warningsWeek: raw.warnings,
		usageMinutesWeek: raw.usage_min,
		chairs
	};
}

export const mapApi = {
	async getMap(): Promise<Floor[]> {
		const raw = await request<any>('/api/map/?timeframe=week');
		return (raw.floors ?? []).map((f: any) => ({
			id: f.id,
			name: f.name,
			order: f.order,
			rooms: f.rooms ?? [],
			desks: (f.desks ?? []).map(mapDesk)
		}));
	},

	async saveLayout(floors: Floor[]): Promise<Floor[]> {
		const payload = floors.map((f) => ({
			id: f.id,
			name: f.name,
			order: f.order,
			rooms: f.rooms.map((r) => ({
				id: r.id,
				name: r.name,
				cells: r.cells,
				color: r.color ?? null
			})),
			desks: f.desks.map((d) => ({
				id: d.id,
				name: d.name,
				px: d.px,
				py: d.py,
				pw: d.pw,
				ph: d.ph,
				rotation: d.rotation,
				chairs: d.chairs ?? EMPTY_CHAIRS
			}))
		}));
		const raw = await request<any>('/api/map/layout', {
			method: 'PUT',
			headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify({ floors: payload })
		});
		return (raw.floors ?? []).map((f: any) => ({
			id: f.id,
			name: f.name,
			order: f.order,
			rooms: f.rooms ?? [],
			desks: (f.desks ?? []).map((d: any) => ({
				id: d.id,
				name: d.name,
				px: d.px,
				py: d.py,
				pw: d.pw,
				ph: d.ph,
				rotation: d.rotation,
				online: true,
				occupied: false,
				occupied_by_user_id: null,
				occupied_by_user_name: null,
				occupied_since: null,
				temperature: 0,
				light: 0,
				humidity: 0,
				errorsWeek: 0,
				warningsWeek: 0,
				usageMinutesWeek: 0,
				chairs: d.chairs ?? EMPTY_CHAIRS
			}))
		}));
	}
};