<script lang="ts">
	import type { Floor } from '../types';
	import { CELL_SIZE, STAGE_SIZE_PX } from '../constants';
	import { roomPath, roomCentroid } from '../roomPath';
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
			stroke-width="0.12"
			stroke-opacity="0.8"
			vector-effect="non-scaling-stroke"
		/>
	{/each}
</svg>

{#if mode !== 'mini'}
	{#each visible as room (room.id)}
		{@const c = roomCentroid(room)}
		<div
			class="pointer-events-none absolute -translate-x-1/2 -translate-y-1/2 whitespace-nowrap text-[10px] font-semibold uppercase tracking-wider text-foreground/70"
			style="left:{c.cx * CELL_SIZE}px;top:{c.cy * CELL_SIZE}px;"
		>{room.name}</div>
	{/each}
{/if}