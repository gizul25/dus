import type { Floor, Desk } from './types';
import { CELL_SIZE } from './constants';

function rect(gx: number, gy: number, gw: number, gh: number): string[] {
	const out: string[] = [];
	for (let x = gx; x < gx + gw; x++)
		for (let y = gy; y < gy + gh; y++) out.push(`${x},${y}`);
	return out;
}

function desk(id: string, gx: number, gy: number, over: Partial<Desk> = {}): Desk {
	return {
		id,
		name: id,
		px: gx * CELL_SIZE,
		py: gy * CELL_SIZE,
		pw: 4 * CELL_SIZE,
		ph: 4 * CELL_SIZE,
		rotation: 0,
		occupied: false,
		temperature: 21,
		light: 0.5,
		humidity: 45,
		errorsWeek: 0,
		warningsWeek: 0,
		usageMinutesWeek: 0,
		...over
	};
}

export function createMockFloors(): Floor[] {
	return [
		{
			id: 'floor-1',
			name: 'Ground floor',
			order: 0,
			rooms: [
				{ id: 'r1', name: 'Open Space', cells: rect(2, 2, 26, 26) },
				{ id: 'r2', name: 'Meeting Room', cells: rect(30, 2, 16, 13) },
				{ id: 'r3', name: 'Focus Room', cells: rect(30, 17, 16, 11) }
			],
			desks: [
				desk('D-01', 4, 6, { occupied: true, temperature: 22.5, light: 0.55, humidity: 45, warningsWeek: 2, usageMinutesWeek: 1240 }),
				desk('D-02', 9, 6, { temperature: 21.8, light: 0.62, humidity: 48, errorsWeek: 1, usageMinutesWeek: 980 }),
				desk('D-03', 14, 6, { occupied: true, temperature: 24.1, light: 0.48, humidity: 52, warningsWeek: 1, usageMinutesWeek: 1520 }),
				desk('D-04', 19, 6, { temperature: 20.2, light: 0.38, humidity: 42, usageMinutesWeek: 620 }),
				desk('D-05', 24, 6, { temperature: 19.5, light: 0.3, humidity: 40, usageMinutesWeek: 450 }),
				desk('D-06', 4, 16, { occupied: true, temperature: 23.4, light: 0.66, humidity: 50, errorsWeek: 2, warningsWeek: 3, usageMinutesWeek: 1680 }),
				desk('D-07', 9, 16, { occupied: true, temperature: 25.8, light: 0.72, humidity: 58, errorsWeek: 1, warningsWeek: 1, usageMinutesWeek: 1100 }),
				desk('D-08', 14, 16, { temperature: 21, light: 0.44, humidity: 46, warningsWeek: 1, usageMinutesWeek: 720 }),
				desk('D-09', 19, 16, { occupied: true, temperature: 22.9, light: 0.58, humidity: 47, usageMinutesWeek: 1340 }),
				desk('D-10', 24, 16, { temperature: 20.7, light: 0.35, humidity: 43, warningsWeek: 2, usageMinutesWeek: 810 }),
				desk('D-11', 33, 5, { occupied: true, temperature: 24, light: 0.6, humidity: 55, warningsWeek: 1, usageMinutesWeek: 980 }),
				desk('D-12', 33, 20, { temperature: 20.5, light: 0.4, humidity: 41, usageMinutesWeek: 240 })
			]
		},
		{
			id: 'floor-2',
			name: 'First floor',
			order: 1,
			rooms: [
				{ id: 'r4', name: 'Engineering', cells: rect(2, 2, 44, 14) },
				{ id: 'r5', name: 'Meeting A', cells: rect(2, 18, 20, 10) },
				{ id: 'r6', name: 'Meeting B', cells: rect(24, 18, 22, 10) }
			],
			desks: [
				desk('D-13', 4, 6, { occupied: true, temperature: 22, light: 0.5, humidity: 44, warningsWeek: 1, usageMinutesWeek: 540 }),
				desk('D-14', 9, 6, { temperature: 21.5, light: 0.42, humidity: 43, usageMinutesWeek: 320 }),
				desk('D-15', 14, 6, { occupied: true, temperature: 23.2, light: 0.58, humidity: 49, usageMinutesWeek: 880 }),
				desk('D-16', 19, 6, { occupied: true, temperature: 23.8, light: 0.64, humidity: 51, errorsWeek: 1, warningsWeek: 2, usageMinutesWeek: 1120 })
			]
		}
	];
}