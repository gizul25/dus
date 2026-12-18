import type { Room } from './types';

export function roomPath(cells: string[]): string {
	if (cells.length === 0) {
		return '';
	}
	
	const cellSet = new Set(cells);
	const edges = new Map<string, [number, number]>();
	const starts: [number, number][] = [];

	const add = (x1: number, y1: number, x2: number, y2: number) => {
		edges.set(`${x1},${y1}`, [x2, y2]);
		starts.push([x1, y1]);
	};

	for (const cell of cells) {
		const [x, y] = cell.split(',').map(Number);
		if (!cellSet.has(`${x},${y - 1}`)) {
			add(x, y, x + 1, y);
		}
		if (!cellSet.has(`${x + 1},${y}`)) {
			add(x + 1, y, x + 1, y + 1);
		}
		if (!cellSet.has(`${x},${y + 1}`)) {
			add(x + 1, y + 1, x, y + 1);
		}
		if (!cellSet.has(`${x - 1},${y}`)) {
			add(x, y + 1, x, y);
		}
	}

	const visited = new Set<string>();
	const loops: string[] = [];

	for (const [sx, sy] of starts) {
		if (visited.has(`${sx},${sy}`)) {
			continue;
		}
		let path = `M${sx},${sy}`;
		let cx = sx, cy = sy;
		while (true) {
			visited.add(`${cx},${cy}`);
			const next = edges.get(`${cx},${cy}`);
			if (!next) {
				break;
			}
			const [nx, ny] = next;
			path += ` L${nx},${ny}`;
			if (nx === sx && ny === sy) {
				path += ' Z';
				break;
			}
			cx = nx;
			cy = ny;
		}
		loops.push(path);
	}
	return loops.join(' ');
}

export function roomCentroid(room: Room): { cx: number; cy: number } {
	const pts = room.cells.map((c) => c.split(',').map(Number));
	if (pts.length === 0) {
		return { cx: 0, cy: 0 };
	}

	const sx = pts.reduce((a, p) => a + p[0] + 0.5, 0);
	const sy = pts.reduce((a, p) => a + p[1] + 0.5, 0);
	return { cx: sx / pts.length, cy: sy / pts.length };
}