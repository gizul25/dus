import type { Desk, FilterKey } from './types';

export interface Scale {
	min: number;
	max: number;
	from: string;
	to: string;
	label: string;
	format: (v: number) => string;
}

export const scales: Record<Exclude<FilterKey, 'occupation'>, Scale> = {
	temperature: { min: 18, max: 28, from: '#3b82f6', to: '#ef4444', label: 'Temperature', format: (v) => `${v.toFixed(1)} °C` },
	light: { min: 0, max: 1, from: '#1e293b', to: '#fde047', label: 'Light', format: (v) => `${(v * 100).toFixed(0)} %` },
	humidity: { min: 20, max: 80, from: '#a16207', to: '#38bdf8', label: 'Humidity', format: (v) => `${v.toFixed(0)} %` },
	errors: { min: 0, max: 5, from: '#334155', to: '#dc2626', label: 'Errors (week)', format: (v) => String(Math.round(v)) },
	warnings: { min: 0, max: 5, from: '#334155', to: '#f59e0b', label: 'Warnings (week)', format: (v) => String(Math.round(v)) },
	usage: { min: 0, max: 2000, from: '#334155', to: '#22d3ee', label: 'Usage (week)', format: (v) => `${Math.round(v / 60)} h` }
};

function hexRgb(hex: string): [number, number, number] {
	const h = hex.replace('#', '');
	return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
}

export function heatColor(value: number, s: { min: number; max: number; from: string; to: string }): string {
	if (!Number.isFinite(value)) {
		value = s.min;
	}

	const t = s.max > s.min ? Math.max(0, Math.min(1, (value - s.min) / (s.max - s.min))) : 0.5;
	const [r0, g0, b0] = hexRgb(s.from);
	const [r1, g1, b1] = hexRgb(s.to);
	return `rgb(${Math.round(r0 + (r1 - r0) * t)}, ${Math.round(g0 + (g1 - g0) * t)}, ${Math.round(b0 + (b1 - b0) * t)})`;
}

export function deskValue(d: Desk, f: FilterKey): number {
	switch (f) {
		case 'temperature': return d.temperature;
		case 'light': return d.light;
		case 'humidity': return d.humidity;
		case 'errors': return d.errorsWeek;
		case 'warnings': return d.warningsWeek;
		case 'usage': return d.usageMinutesWeek;
		case 'occupation': return d.occupied ? 1 : 0;
	}
}

export function deskColor(d: Desk, f: FilterKey): string {
	if (f === 'occupation') {
		return d.occupied ? 'var(--chart-4)' : 'var(--chart-2)';
	}
	return heatColor(deskValue(d, f), scales[f]);
}

export function deskMatchesSearch(d: Desk, query: string): boolean {
	const q = query.toLowerCase().trim();
	if (!q) return true;
	if (d.name.toLowerCase().includes(q)) return true;
	if (d.id.toLowerCase().includes(q)) return true;
	if (d.occupied_by_user_name?.toLowerCase().includes(q)) return true;
	return false;
}