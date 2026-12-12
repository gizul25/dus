<script lang="ts">
	import type { Desk, EditTool, FilterKey, Floor, Room } from './types';
	import { GRID_COLS, GRID_ROWS, STAGE_WIDTH, STAGE_HEIGHT } from './types';
	import { deskColor, deskValue, scales } from './heatmap';
	import { getViewportCtx } from './viewportContext';
	import DeskPopup from './DeskPopup.svelte';
	import RoomPopup from './RoomPopup.svelte';

	interface Props {
		floor: Floor;
		filter: FilterKey;
		mode: 'mini' | 'view' | 'edit';
		tool: EditTool;
		selectedDeskId: string | null;
		selectedRoomId: string | null;
		onDeskClick: (id: string) => void;
		onDeskUpdate: (id: string, patch: Partial<Desk>) => void;
		onDeskRemove: (id: string) => void;
		onRoomPaint: (cells: string[]) => void;
		onRoomErase: (cells: string[]) => void;
		onRoomSelect: (id: string) => void;
		onRoomRename: (id: string, name: string) => void;
		onRoomRemove: (id: string) => void;
		onEmptyClick: () => void;
	}
	let {
		floor, filter, mode, tool,
		selectedDeskId, selectedRoomId,
		onDeskClick, onDeskUpdate, onDeskRemove,
		onRoomPaint, onRoomErase, onRoomSelect, onRoomRename, onRoomRemove,
		onEmptyClick
	}: Props = $props();

	const vp = getViewportCtx();

	// ── cell helpers ──────────────────────────────────────────────────
	const cellSize = STAGE_WIDTH / GRID_COLS; // = CELL_SIZE

	function cellFromPointer(e: PointerEvent | MouseEvent): { gx: number; gy: number } {
		const p = vp ? vp.toStage(e) : { x: 0, y: 0 };
		const gx = Math.max(0, Math.min(GRID_COLS - 1, Math.floor(p.x / cellSize)));
		const gy = Math.max(0, Math.min(GRID_ROWS - 1, Math.floor(p.y / cellSize)));
		return { gx, gy };
	}

	function cellKey(gx: number, gy: number) { return `${gx},${gy}`; }

	// ── room rendering ────────────────────────────────────────────────
	function neighbor(room: Room, gx: number, gy: number, dx: number, dy: number) {
		if (gx + dx < 0 || gx + dx >= GRID_COLS) return false;
		if (gy + dy < 0 || gy + dy >= GRID_ROWS) return false;
		return room.cells.includes(cellKey(gx + dx, gy + dy));
	}

	function parseCells(cells: string[]): { x: number; y: number }[] {
		return cells.map((c) => {
			const [x, y] = c.split(',').map(Number);
			return { x, y };
		});
	}

	function roomCentroid(room: Room): { cx: number; cy: number } {
		const pts = parseCells(room.cells);
		if (pts.length === 0) return { cx: 0, cy: 0 };
		const sx = pts.reduce((a, p) => a + p.x, 0) + pts.length / 2;
		const sy = pts.reduce((a, p) => a + p.y, 0) + pts.length / 2;
		return { cx: sx / pts.length, cy: sy / pts.length };
	}

	// ── painting / erasing ────────────────────────────────────────────
	let painting = $state<'paint' | 'erase' | null>(null);
	let paintBuf: string[] = [];
	let paintLastKey = '';

	function overlayDown(e: PointerEvent) {
		if (mode !== 'edit') return;
		if (tool !== 'paint' && tool !== 'erase' && tool !== 'select') return;
		e.stopPropagation();
		const { gx, gy } = cellFromPointer(e);
		const key = cellKey(gx, gy);
		if (tool === 'paint') {
			painting = 'paint';
			paintBuf = [key];
			paintLastKey = key;
		} else if (tool === 'erase') {
			painting = 'erase';
			paintBuf = [key];
			paintLastKey = key;
		} else if (tool === 'select') {
			const room = floor.rooms.find((r) => r.cells.includes(key));
			if (room) onRoomSelect(room.id);
			else onEmptyClick();
		}
		(e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
	}

	function overlayMove(e: PointerEvent) {
		if (!painting) return;
		const { gx, gy } = cellFromPointer(e);
		const key = cellKey(gx, gy);
		if (key !== paintLastKey) {
			paintLastKey = key;
			if (!paintBuf.includes(key)) paintBuf = [...paintBuf, key];
		}
	}

	function overlayUp() {
		if (!painting) return;
		const cells = paintBuf;
		painting = null;
		paintBuf = [];
		paintLastKey = '';
		if (cells.length === 0) return;
		if (tool === 'paint') onRoomPaint(cells);
		else if (tool === 'erase') onRoomErase(cells);
	}

	// ── desk drag ─────────────────────────────────────────────────────
	let deskDrag: { id: string; offX: number; offY: number; moved: boolean } | null = null;

	function deskDown(e: PointerEvent, desk: Desk) {
		if (mode !== 'edit' || tool !== 'select') return;
		e.stopPropagation();
		const { gx, gy } = cellFromPointer(e);
		deskDrag = { id: desk.id, offX: gx - desk.gx, offY: gy - desk.gy, moved: false };
		(e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
	}

	function deskMove(e: PointerEvent) {
		if (!deskDrag) return;
		const desk = floor.desks.find((d) => d.id === deskDrag!.id);
		if (!desk) return;
		const { gx, gy } = cellFromPointer(e);
		const ngx = Math.max(0, Math.min(GRID_COLS - desk.gw, gx - deskDrag.offX));
		const ngy = Math.max(0, Math.min(GRID_ROWS - desk.gh, gy - deskDrag.offY));
		if (ngx !== desk.gx || ngy !== desk.gy) deskDrag.moved = true;
		onDeskUpdate(desk.id, { gx: ngx, gy: ngy });
	}

	function deskUp() {
		if (deskDrag) {
			// remember the moved flag briefly so a click that follows doesn't open the popup
			const moved = deskDrag.moved;
			deskDrag = null;
			if (moved) {
				suppressClick = true;
				queueMicrotask(() => (suppressClick = false));
			}
		}
	}

	let suppressClick = false;

	function deskClick(e: MouseEvent, desk: Desk) {
		e.stopPropagation();
		if (suppressClick) return;
		if (mode === 'mini') return;
		onDeskClick(desk.id);
	}

	function deskRotate(id: string, rotation: number) {
		onDeskUpdate(id, { rotation });
	}
</script>

<div
	class="relative"
	style="width:{STAGE_WIDTH}px;height:{STAGE_HEIGHT}px;"
	role="presentation"
	onpointermove={deskMove}
	onpointerup={deskUp}
	onpointercancel={deskUp}
>
	<!-- grid background -->
	<div
		class="pointer-events-none absolute inset-0"
		style="background-image: linear-gradient(to right, color-mix(in oklch, var(--border) 70%, transparent) 1px, transparent 1px), linear-gradient(to bottom, color-mix(in oklch, var(--border) 70%, transparent) 1px, transparent 1px); background-size: {cellSize}px {cellSize}px;"
	></div>

	<!-- rooms via SVG (fill + walls) -->
	<svg
		viewBox="0 0 {GRID_COLS} {GRID_ROWS}"
		preserveAspectRatio="none"
		class="pointer-events-none absolute inset-0 h-full w-full"
	>
		{#each floor.rooms as room (room.id)}
			<!-- fill -->
			{#each room.cells as cell}
				{@const [x, y] = cell.split(',').map(Number)}
				<rect
					x={x} y={y} width="1" height="1"
					fill={selectedRoomId === room.id ? 'color-mix(in oklch, var(--primary) 22%, transparent)' : 'color-mix(in oklch, var(--muted-foreground) 8%, transparent)'}
				/>
			{/each}
			<!-- walls: one line per side without a neighbor -->
			{#each room.cells as cell}
				{@const [x, y] = cell.split(',').map(Number)}
				{#if !neighbor(room, x, y, -1, 0)}
					<line x1={x} y1={y} x2={x} y2={y + 1} stroke="var(--foreground)" stroke-width="0.12" stroke-opacity="0.8" />
				{/if}
				{#if !neighbor(room, x, y, 1, 0)}
					<line x1={x + 1} y1={y} x2={x + 1} y2={y + 1} stroke="var(--foreground)" stroke-width="0.12" stroke-opacity="0.8" />
				{/if}
				{#if !neighbor(room, x, y, 0, -1)}
					<line x1={x} y1={y} x2={x + 1} y2={y} stroke="var(--foreground)" stroke-width="0.12" stroke-opacity="0.8" />
				{/if}
				{#if !neighbor(room, x, y, 0, 1)}
					<line x1={x} y1={y + 1} x2={x + 1} y2={y + 1} stroke="var(--foreground)" stroke-width="0.12" stroke-opacity="0.8" />
				{/if}
			{/each}
		{/each}
	</svg>

	<!-- room name labels -->
	{#each floor.rooms as room (room.id)}
		{@const c = roomCentroid(room)}
		<div
			class="pointer-events-none absolute -translate-x-1/2 -translate-y-1/2 text-[10px] font-semibold uppercase tracking-wider text-foreground/70"
			style="left:{(c.cx / GRID_COLS) * 100}%;top:{(c.cy / GRID_ROWS) * 100}%;"
		>
			{room.name}
		</div>
	{/each}

	<!-- edit overlay (sits under desks for pointer z-order) -->
	{#if mode === 'edit' && tool !== 'pan'}
		<div
			class="absolute inset-0 {tool === 'select' ? '' : 'cursor-crosshair'}"
			data-interactive
			role="presentation"
			onpointerdown={overlayDown}
			onpointermove={overlayMove}
			onpointerup={overlayUp}
			onpointercancel={overlayUp}
		></div>
	{/if}

	<!-- desks -->
	{#each floor.desks as desk (desk.id)}
		{@const pctX = (desk.gx / GRID_COLS) * 100}
		{@const pctY = (desk.gy / GRID_ROWS) * 100}
		{@const pctW = (desk.gw / GRID_COLS) * 100}
		{@const pctH = (desk.gh / GRID_ROWS) * 100}
		<div
			class="pointer-events-none absolute"
			style="left:{pctX}%;top:{pctY}%;width:{pctW}%;height:{pctH}%;"
		>
			<div
				class="pointer-events-auto h-full w-full"
				style={`transform: rotate(${desk.rotation}deg); transform-origin: center center; transition: transform 150ms ease;`}
			>
				<button
					type="button"
					data-interactive
					class="relative h-full w-full rounded-md border border-black/20 shadow-sm transition-[box-shadow,filter] hover:shadow-md hover:brightness-110
						{desk.id === selectedDeskId ? 'ring-2 ring-primary ring-offset-1 ring-offset-background' : ''}
						{mode === 'edit' && tool === 'select' ? 'cursor-grab active:cursor-grabbing' : 'cursor-pointer'}"
					style={`background:${deskColor(desk, filter)};touch-action:none`}
					onpointerdown={(e) => deskDown(e, desk)}
					onclick={(e) => deskClick(e, desk)}
					aria-label={`Desk ${desk.name}`}
				>
					{#if mode !== 'mini'}
						<span class="pointer-events-none absolute inset-x-0 top-0.5 text-center text-[9px] font-semibold text-white drop-shadow-[0_1px_1px_rgba(0,0,0,0.85)]">
							{desk.name}
						</span>
						{#if filter !== 'occupation'}
							<span class="pointer-events-none absolute inset-x-0 bottom-0.5 text-center text-[9px] font-mono font-semibold text-white drop-shadow-[0_1px_1px_rgba(0,0,0,0.85)]">
								{scales[filter].format(deskValue(desk, filter))}
							</span>
						{/if}
					{/if}
				</button>
			</div>

			{#if mode === 'view' && desk.id === selectedDeskId}
				<div
					data-interactive
					class="pointer-events-auto absolute left-1/2 z-30 -translate-x-1/2 {desk.gy + desk.gh / 2 > GRID_ROWS / 2 ? 'bottom-full mb-2' : 'top-full mt-2'}"
					onclick={(e) => e.stopPropagation()}
					role="presentation"
				>
					<DeskPopup {desk} editable={false} onRotate={() => {}} onDelete={() => {}} onClose={onEmptyClick} />
				</div>
			{/if}

			{#if mode === 'edit' && desk.id === selectedDeskId}
				<div
					data-interactive
					class="pointer-events-auto absolute left-1/2 z-30 -translate-x-1/2 {desk.gy + desk.gh / 2 > GRID_ROWS / 2 ? 'bottom-full mb-2' : 'top-full mt-2'}"
					onclick={(e) => e.stopPropagation()}
					role="presentation"
				>
					<DeskPopup
						{desk}
						editable
						onRotate={(deg) => deskRotate(desk.id, deg)}
						onDelete={() => onDeskRemove(desk.id)}
						onClose={onEmptyClick}
					/>
				</div>
			{/if}
		</div>
	{/each}

	<!-- room popup (edit only) -->
	{#if mode === 'edit' && selectedRoomId}
		{@const room = floor.rooms.find((r) => r.id === selectedRoomId)}
		{#if room}
			{@const c = roomCentroid(room)}
			<div
				data-interactive
				class="pointer-events-auto absolute z-30 -translate-x-1/2 -translate-y-full"
				style="left:{(c.cx / GRID_COLS) * 100}%;top:{(c.cy / GRID_ROWS) * 100}%;margin-top:-8px;"
				onclick={(e) => e.stopPropagation()}
				role="presentation"
			>
				<RoomPopup
					{room}
					onRename={(name) => onRoomRename(room.id, name)}
					onDelete={() => onRoomRemove(room.id)}
					onClose={onEmptyClick}
				/>
			</div>
		{/if}
	{/if}
</div>