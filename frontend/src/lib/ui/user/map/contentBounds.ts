import type { Floor, Bounds } from './types';
import { CELL_SIZE, STAGE_MIN_PX, STAGE_MAX_PX } from './constants';

export function computeContentBounds(floor: Floor | null): Bounds {
	if (!floor) {
		return { minX: STAGE_MIN_PX, minY: STAGE_MIN_PX, maxX: STAGE_MAX_PX, maxY: STAGE_MAX_PX };
	}
	
	let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;

	for (const r of floor.rooms) {
		for (const c of r.cells) {
			const [x, y] = c.split(',').map(Number);
			minX = Math.min(minX, x * CELL_SIZE);
			minY = Math.min(minY, y * CELL_SIZE);
			maxX = Math.max(maxX, (x + 1) * CELL_SIZE);
			maxY = Math.max(maxY, (y + 1) * CELL_SIZE);
		}
	}
	for (const d of floor.desks) {
		minX = Math.min(minX, d.px);
		minY = Math.min(minY, d.py);
		maxX = Math.max(maxX, d.px + d.pw);
		maxY = Math.max(maxY, d.py + d.ph);
	}

	if (!Number.isFinite(minX)) {
		return { minX: 0, minY: 0, maxX: 48 * CELL_SIZE, maxY: 30 * CELL_SIZE };
	}

	const pad = 2 * CELL_SIZE;
	return { minX: minX - pad, minY: minY - pad, maxX: maxX + pad, maxY: maxY + pad };
}

export function intersects(a: Bounds, b: Bounds): boolean {
	return a.minX < b.maxX && a.maxX > b.minX && a.minY < b.maxY && a.maxY > b.minY;
}