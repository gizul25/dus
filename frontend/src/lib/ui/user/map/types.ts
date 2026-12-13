export type FilterKey =
	| 'occupation'
	| 'temperature'
	| 'light'
	| 'humidity'
	| 'errors'
	| 'warnings'
	| 'usage';

export type EditTool = 'pan' | 'select';
export type MapMode = 'mini' | 'view' | 'edit';

export interface Room {
	id: string;
	name: string;
	cells: string[];
	color?: string;
}

export interface Desk {
	id: string;
	name: string;
	px: number;
	py: number;
	pw: number;
	ph: number;
	rotation: number;
	occupied: boolean;
	temperature: number;
	light: number;
	humidity: number;
	errorsWeek: number;
	warningsWeek: number;
	usageMinutesWeek: number;
}

export interface Floor {
	id: string;
	name: string;
	order: number;
	rooms: Room[];
	desks: Desk[];
}

export interface Bounds {
	minX: number;
	minY: number;
	maxX: number;
	maxY: number;
}

export interface CellPos {
	gx: number;
	gy: number;
}