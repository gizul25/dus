<script lang="ts">
	import type { Desk, EditTool, FilterKey, Floor, CellPos, Room } from '../types';
	import { CELL_SIZE, STAGE_SIZE_PX } from '../constants';
	import { getViewportCtx } from '../store/viewportContext';
	import { viewStore } from '../store/view.svelte';
	import RoomLayer from './RoomLayer.svelte';
	import DeskLayer from './DeskLayer.svelte';
	import DeskPopup from '../chrome/DeskPopup.svelte';
	import RoomPopup from '../chrome/RoomPopup.svelte';
	import CellActionPopup from '../chrome/CellActionPopup.svelte';
	import DraggablePopup from '../chrome/DraggablePopup.svelte';

	interface Props {
		floor: Floor;
		filter: FilterKey;
		mode: 'mini' | 'view' | 'edit';
		tool: EditTool;
		selectedDeskId: string | null;
		selectedRoomId: string | null;
		cellPopup: CellPos | null;
		recentColors: string[];
		onDeskClick: (id: string) => void;
		onDeskUpdate: (id: string, patch: Partial<Desk>) => void;
		onDeskRemove: (id: string) => void;
		onRoomPaint: (cells: string[]) => void;
		onRoomErase: (cells: string[]) => void;
		onRoomSelect: (id: string) => void;
		onRoomRename: (id: string, name: string) => void;
		onRoomColorChange: (id: string, color: string | undefined) => void;
		onRoomRemove: (id: string) => void;
		onEmptyCellClick: (gx: number, gy: number) => void;
		onAddDeskAt: (gx: number, gy: number) => void;
		onAddRoomAt: (gx: number, gy: number) => void;
		onCloseCellPopup: () => void;
		onEmptyClick: () => void;
	}

	let {
		floor,
		filter,
		mode,
		tool,
		selectedDeskId,
		selectedRoomId,
		cellPopup,
		recentColors,
		onDeskClick,
		onDeskUpdate,
		onDeskRemove,
		onRoomPaint,
		onRoomErase,
		onRoomSelect,
		onRoomRename,
		onRoomColorChange,
		onRoomRemove,
		onEmptyCellClick,
		onAddDeskAt,
		onAddRoomAt,
		onCloseCellPopup,
		onEmptyClick
	}: Props = $props();

	const vp = getViewportCtx();

	function cellFromPointer(e: PointerEvent | MouseEvent) {
		const p = vp ? vp.toStage(e) : { x: 0, y: 0 };
		return { gx: Math.floor(p.x / CELL_SIZE), gy: Math.floor(p.y / CELL_SIZE) };
	}

	const cellKey = (x: number, y: number) => `${x},${y}`;

	let painting = $state(false);
	let paintBuf: string[] = [];
	let paintLastKey = '';

	function overlayDown(e: PointerEvent) {
		if (mode !== 'edit' || tool !== 'select') {
			return;
		}
		e.stopPropagation();
		e.preventDefault();
		if (e.button !== 0) {
			return;
		}
		const { gx, gy } = cellFromPointer(e);
		const key = cellKey(gx, gy);
		const roomAtCell = floor.rooms.find((r) => r.cells.includes(key));
		if (roomAtCell) {
			onRoomSelect(roomAtCell.id);
			return;
		}
		if (selectedRoomId) {
			painting = true;
			paintBuf = [key];
			paintLastKey = key;
			(e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
			return;
		}
		onEmptyCellClick(gx, gy);
	}

	function overlayMove(e: PointerEvent) {
		if (!painting) {
			return;
		}
		const { gx, gy } = cellFromPointer(e);
		const key = cellKey(gx, gy);
		if (key !== paintLastKey && !paintBuf.includes(key)) {
			paintLastKey = key;
			paintBuf = [...paintBuf, key];
		}
	}

	function overlayUp() {
		if (!painting) {
			return;
		}
		const cells = paintBuf;
		painting = false;
		paintBuf = [];
		paintLastKey = '';
		if (cells.length > 0) {
			onRoomPaint(cells);
		}
	}

	function overlayContextMenu(e: MouseEvent) {
		if (mode !== 'edit' || tool !== 'select' || !selectedRoomId) {
			return;
		}
		e.preventDefault();
		const { gx, gy } = cellFromPointer(e);
		const key = cellKey(gx, gy);
		const room = floor.rooms.find((r) => r.id === selectedRoomId);
		if (room && room.cells.includes(key)) {
			onRoomErase([key]);
		}
	}

	function onStageClick(e: MouseEvent) {
		if (mode !== 'view') {
			return;
		}
		if ((e.target as HTMLElement).closest('[data-interactive]')) {
			return;
		}
		onEmptyClick();
	}

	function roomTopRight(room: Room): { x: number; y: number } {
		let minY = Infinity;
		for (const c of room.cells) {
			const y = Number(c.split(',')[1]);
			if (y < minY) {
				minY = y;
			}
		}
		let maxX = -Infinity;
		for (const c of room.cells) {
			const [x, y] = c.split(',').map(Number);
			if (y === minY && x > maxX) {
				maxX = x;
			}
		}
		return { x: (maxX + 1) * CELL_SIZE, y: minY * CELL_SIZE };
	}

	function roomTopLeft(room: Room): { x: number; y: number } {
		let minY = Infinity;
		for (const c of room.cells) {
			const y = Number(c.split(',')[1]);
			if (y < minY) {
				minY = y;
			}
		}
		let minX = Infinity;
		for (const c of room.cells) {
			const [x, y] = c.split(',').map(Number);
			if (y === minY && x < minX) {
				minX = x;
			}
		}
		return { x: minX * CELL_SIZE, y: minY * CELL_SIZE };
	}

	function deskAnchor(desk: Desk): { x: number; y: number; transform: string } | null {
		if (!vp) {
			return null;
		}
		const vb = vp.visibleBounds();
		const cx = desk.px + desk.pw / 2;
		const above = desk.py + desk.ph / 2 > (vb.minY + vb.maxY) / 2;
		if (above) {
			return { x: cx, y: desk.py, transform: 'translate(-50%, calc(-100% - 8px))' };
		}
		return { x: cx, y: desk.py + desk.ph, transform: 'translate(-50%, 8px)' };
	}

	function roomAnchor(room: Room): { x: number; y: number; transform: string } | null {
		if (!vp) {
			return null;
		}
		const tr = roomTopRight(room);
		const vb = vp.visibleBounds();
		const POPUP_WIDTH = 288;
		const GAP = 8;
		if (tr.x + GAP + POPUP_WIDTH <= vb.maxX) {
			return { x: tr.x + GAP, y: tr.y, transform: 'translate(0, 0)' };
		}
		const tl = roomTopLeft(room);
		return { x: tl.x - GAP, y: tr.y, transform: 'translate(-100%, 0)' };
	}

	function cellAnchor(cell: CellPos): { x: number; y: number; transform: string } | null {
		if (!vp) {
			return null;
		}
		const cx = (cell.gx + 0.5) * CELL_SIZE;
		const vb = vp.visibleBounds();
		const above = (cell.gy + 0.5) * CELL_SIZE > (vb.minY + vb.maxY) / 2;
		const y = above ? cell.gy * CELL_SIZE : (cell.gy + 1) * CELL_SIZE;
		const ty = above ? 'calc(-100% - 4px)' : '4px';
		return { x: cx, y, transform: `translate(-50%, ${ty})` };
	}

	const deskForPopup = $derived(
		mode !== 'mini' && selectedDeskId
			? floor.desks.find((d) => d.id === selectedDeskId) ?? null
			: null
	);
	const deskPos = $derived(deskForPopup ? deskAnchor(deskForPopup) : null);
	const showDeskPopup = $derived(
		!!deskForPopup && !!deskPos && !viewStore.deskInteracting && !cellPopup
	);

	const roomForPopup = $derived(
		mode === 'edit' && tool === 'select' && selectedRoomId && !cellPopup
			? floor.rooms.find((r) => r.id === selectedRoomId) ?? null
			: null
	);
	const roomPos = $derived(roomForPopup ? roomAnchor(roomForPopup) : null);

	const cellPos = $derived(cellPopup ? cellAnchor(cellPopup) : null);
</script>

<div
	class="relative"
	style="width:{STAGE_SIZE_PX}px;height:{STAGE_SIZE_PX}px;"
	role="presentation"
	onclick={onStageClick}
>
	<RoomLayer {floor} mode={mode} {selectedRoomId} />

	{#if mode === 'edit' && tool === 'select'}
		<div
			class="absolute inset-0 cursor-crosshair"
			data-interactive
			role="presentation"
			onpointerdown={overlayDown}
			onpointermove={overlayMove}
			onpointerup={overlayUp}
			onpointercancel={overlayUp}
			oncontextmenu={overlayContextMenu}
		></div>
	{/if}

	<DeskLayer
		{floor}
		{filter}
		{mode}
		{tool}
		{selectedDeskId}
		{onDeskClick}
		{onDeskUpdate}
	/>

	{#if showDeskPopup && deskForPopup && deskPos}
		<DraggablePopup
			anchorX={deskPos.x}
			anchorY={deskPos.y}
			anchorTransform={deskPos.transform}
		>
			<DeskPopup
				desk={deskForPopup}
				editable={mode === 'edit' && deskForPopup.online}
				onRotate={(deg) => onDeskUpdate(deskForPopup.id, { rotation: deg })}
				onChairsChange={(chairs) => onDeskUpdate(deskForPopup.id, { chairs })}
				onDelete={() => onDeskRemove(deskForPopup.id)}
				onClose={onEmptyClick}
			/>
		</DraggablePopup>
	{/if}

	{#if roomForPopup && roomPos}
		<DraggablePopup
			anchorX={roomPos.x}
			anchorY={roomPos.y}
			anchorTransform={roomPos.transform}
		>
			<RoomPopup
				room={roomForPopup}
				{recentColors}
				onRename={(name) => onRoomRename(roomForPopup.id, name)}
				onColorChange={(c) => onRoomColorChange(roomForPopup.id, c)}
				onDelete={() => onRoomRemove(roomForPopup.id)}
				onClose={onEmptyClick}
			/>
		</DraggablePopup>
	{/if}

	{#if cellPopup && cellPos}
		<DraggablePopup
			anchorX={cellPos.x}
			anchorY={cellPos.y}
			anchorTransform={cellPos.transform}
		>
			<CellActionPopup
				gx={cellPopup.gx}
				gy={cellPopup.gy}
				onAddDesk={() => onAddDeskAt(cellPopup!.gx, cellPopup!.gy)}
				onAddRoom={() => onAddRoomAt(cellPopup!.gx, cellPopup!.gy)}
				onClose={onCloseCellPopup}
			/>
		</DraggablePopup>
	{/if}
</div>