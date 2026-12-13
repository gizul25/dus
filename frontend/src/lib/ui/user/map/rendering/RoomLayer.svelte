<script lang="ts">
	import type { Floor, Room } from '../types';
	import { CELL_SIZE, STAGE_SIZE_PX } from '../constants';
	import { roomPath } from '../roomPath';
	import { intersects } from '../contentBounds';
	import { getViewportCtx } from '../store/viewportContext';

	interface Props {
		floor: Floor;
		mode: 'mini' | 'view' | 'edit';
		selectedRoomId: string | null;
	}

	let { floor, mode, selectedRoomId }: Props = $props();

	const vp = getViewportCtx();

	const VIEWBOX_CELLS = STAGE_SIZE_PX / CELL_SIZE;

	const pathCache = new Map<string, string>();
	const bboxCache = new Map<string, { minX: number; minY: number; maxX: number; maxY: number }>();

	function pathFor(cells: string[], key: string): string {
		let d = pathCache.get(key);
		if (d === undefined) {
			d = roomPath(cells);
			pathCache.set(key, d);
		}
		return d;
	}

	function bboxFor(cells: string[], key: string) {
		let b = bboxCache.get(key);
		if (!b) {
			let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
			for (const c of cells) {
				const [x, y] = c.split(',').map(Number);
				minX = Math.min(minX, x * CELL_SIZE);
				minY = Math.min(minY, y * CELL_SIZE);
				maxX = Math.max(maxX, (x + 1) * CELL_SIZE);
				maxY = Math.max(maxY, (y + 1) * CELL_SIZE);
			}
			b = { minX, minY, maxX, maxY };
			bboxCache.set(key, b);
		}
		return b;
	}

	function roomTopLeft(room: Room): { gx: number; gy: number } {
		let bestY = Infinity;
		let bestX = Infinity;
		for (const c of room.cells) {
			const [x, y] = c.split(',').map(Number);
			if (y < bestY || (y === bestY && x < bestX)) {
				bestY = y;
				bestX = x;
			}
		}
		return { gx: bestX, gy: bestY };
	}

	const visible = $derived.by(() => {
		const vb = vp ? vp.visibleBounds() : { minX: -Infinity, minY: -Infinity, maxX: Infinity, maxY: Infinity };
		return floor.rooms.filter((r) => {
			const key = r.id + '|' + r.cells.join(',');
			return intersects(bboxFor(r.cells, key), vb);
		});
	});

	function defaultFill() {
		return 'color-mix(in oklch, var(--muted-foreground) 10%, transparent)';
	}
	function selectedFill() {
		return 'color-mix(in oklch, var(--primary) 22%, transparent)';
	}
</script>

<svg
	viewBox="0 0 {VIEWBOX_CELLS} {VIEWBOX_CELLS}"
	class="pointer-events-none absolute h-full w-full"
>
	{#each visible as room (room.id)}
		{@const key = room.id + '|' + room.cells.join(',')}
		<path
			d={pathFor(room.cells, key)}
			fill-rule="evenodd"
			fill={room.id === selectedRoomId ? selectedFill() : (room.color ?? defaultFill())}
			stroke="var(--foreground)"
			stroke-width="2"
			vector-effect="non-scaling-stroke"
			stroke-linejoin="round"
		/>
	{/each}
</svg>

{#if mode !== 'mini'}
	{#each visible as room (room.id)}
		{@const tl = roomTopLeft(room)}
		<div
			class="pointer-events-none absolute whitespace-nowrap text-[10px] font-semibold uppercase tracking-wider text-foreground/80"
			style="left:{tl.gx * CELL_SIZE + 6}px;top:{tl.gy * CELL_SIZE + 4}px;"
		>{room.name}</div>
	{/each}
{/if}