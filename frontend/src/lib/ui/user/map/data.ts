import type { Floor, Desk } from './types';
import { CELL_SIZE } from './constants';

function rect(gx: number, gy: number, gw: number, gh: number): string[] {
	const out: string[] = [];
	for (let x = gx; x < gx + gw; x++) {
		for (let y = gy; y < gy + gh; y++) {
			out.push(`${x},${y}`);
		}
	}
		
	return out;
}

function desk(id: string, gx: number, gy: number, sx: number, sy: number, rot:number, over: Partial<Desk> = {}): Desk {
	return {
		id,
		name: id,
		px: gx * CELL_SIZE,
		py: gy * CELL_SIZE,
		pw: sx * CELL_SIZE,
		ph: sy * CELL_SIZE,
		rotation: rot,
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
				{ id: 'r1', name: 'Open Space', cells: rect(2, 2, 23, 27) },
				{ id: 'r2', name: 'Meeting Room', cells: rect(30, 2, 16, 14) },
				{ id: 'r3', name: 'Focus Room', cells: rect(30, 16, 16, 13) },
				{ id: 'r4', name: 'Corridor', cells: rect(25, 2, 5, 27) }
			],
			desks: [
				desk('D-01', 3, 4, 4, 2, 0, { occupied: true, temperature: 22.5, light: 0.55, humidity: 45, warningsWeek: 2, usageMinutesWeek: 1240 }),
				desk('D-02', 3, 7, 4, 2, 0, { temperature: 21.8, light: 0.62, humidity: 48, errorsWeek: 1, usageMinutesWeek: 980 }),
				desk('D-03', 12, 4, 4, 2, 0, { occupied: true, temperature: 24.1, light: 0.48, humidity: 52, warningsWeek: 1, usageMinutesWeek: 1520 }),
				desk('D-04', 12, 7, 4, 2, 0, { temperature: 20.2, light: 0.38, humidity: 42, usageMinutesWeek: 620 }),
				desk('D-05', 20, 4, 4, 2, 0, { temperature: 19.5, light: 0.3, humidity: 40, usageMinutesWeek: 450 }),
				desk('D-06', 20, 7, 4, 2, 0, { occupied: true, temperature: 23.4, light: 0.66, humidity: 50, errorsWeek: 2, warningsWeek: 3, usageMinutesWeek: 1680 }),
				desk('D-07', 3, 13, 4, 2, 0, { occupied: true, temperature: 25.8, light: 0.72, humidity: 58, errorsWeek: 1, warningsWeek: 1, usageMinutesWeek: 1100 }),
				desk('D-08', 3, 16, 4, 2, 0, { temperature: 21, light: 0.44, humidity: 46, warningsWeek: 1, usageMinutesWeek: 720 }),
				desk('D-09', 12, 13, 4, 2, 0, { occupied: true, temperature: 22.9, light: 0.58, humidity: 47, usageMinutesWeek: 1340 }),
				desk('D-10', 12, 16, 4, 2, 0, { temperature: 20.7, light: 0.35, humidity: 43, warningsWeek: 2, usageMinutesWeek: 810 }),
				desk('D-11', 20, 13, 4, 2, 0, { occupied: true, temperature: 22.9, light: 0.58, humidity: 47, usageMinutesWeek: 1340 }),
				desk('D-12', 20, 16, 4, 2, 0, { temperature: 20.7, light: 0.35, humidity: 43, warningsWeek: 2, usageMinutesWeek: 810 }),
				desk('D-13', 3, 22, 4, 2, 0, { occupied: true, temperature: 25.8, light: 0.72, humidity: 58, errorsWeek: 1, warningsWeek: 1, usageMinutesWeek: 1100 }),
				desk('D-14', 3, 25, 4, 2, 0, { temperature: 21, light: 0.44, humidity: 46, warningsWeek: 1, usageMinutesWeek: 720 }),
				desk('D-15', 12, 22, 4, 2, 0, { occupied: true, temperature: 22.9, light: 0.58, humidity: 47, usageMinutesWeek: 1340 }),
				desk('D-16', 12, 25, 4, 2, 0, { temperature: 20.7, light: 0.35, humidity: 43, warningsWeek: 2, usageMinutesWeek: 810 }),
				desk('D-17', 20, 22, 4, 2, 0, { occupied: true, temperature: 22.9, light: 0.58, humidity: 47, usageMinutesWeek: 1340 }),
				desk('D-18', 20, 25, 4, 2, 0, { temperature: 20.7, light: 0.35, humidity: 43, warningsWeek: 2, usageMinutesWeek: 810 }),
				
				desk('D-19', 33, 5, 10, 3, 0, { occupied: true, temperature: 24, light: 0.6, humidity: 55, warningsWeek: 1, usageMinutesWeek: 980 }),
				desk('D-20', 33, 10, 10, 3, 0, { occupied: true, temperature: 24, light: 0.6, humidity: 55, warningsWeek: 1, usageMinutesWeek: 980 }),
				
				desk('D-21', 31, 18, 4, 2, -22.5, { temperature: 20.5, light: 0.4, humidity: 41, usageMinutesWeek: 240 }),
				desk('D-22', 36, 18, 4, 2, -22.5, { temperature: 20.5, light: 0.4, humidity: 41, usageMinutesWeek: 240 }),
				desk('D-23', 41, 18, 4, 2, -22.5, { temperature: 20.5, light: 0.4, humidity: 41, usageMinutesWeek: 240 }),
				desk('D-24', 31, 25, 4, 2, 22.5, { temperature: 20.5, light: 0.4, humidity: 41, usageMinutesWeek: 240 }),
				desk('D-25', 36, 25, 4, 2, 22.5, { temperature: 20.5, light: 0.4, humidity: 41, usageMinutesWeek: 240 }),
				desk('D-26', 41, 25, 4, 2, 22.5, { temperature: 20.5, light: 0.4, humidity: 41, usageMinutesWeek: 240 })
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
				desk('D-13', 4, 6, 4, 2, 0, { occupied: true, temperature: 22, light: 0.5, humidity: 44, warningsWeek: 1, usageMinutesWeek: 540 }),
				desk('D-14', 9, 6, 4, 2, 0, { temperature: 21.5, light: 0.42, humidity: 43, usageMinutesWeek: 320 }),
				desk('D-15', 14, 6, 4, 2, 0, { occupied: true, temperature: 23.2, light: 0.58, humidity: 49, usageMinutesWeek: 880 }),
				desk('D-16', 19, 6, 4, 2, 0, { occupied: true, temperature: 23.8, light: 0.64, humidity: 51, errorsWeek: 1, warningsWeek: 2, usageMinutesWeek: 1120 })
			]
		}
	];
}