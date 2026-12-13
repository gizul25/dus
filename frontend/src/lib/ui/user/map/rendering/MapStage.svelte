<script lang="ts">
	import type { Desk, EditTool, FilterKey, Floor, CellPos } from '../types';
	import { CELL_SIZE, STAGE_SIZE_PX } from '../constants';
	import { getViewportCtx } from '../store/viewportContext';
	import { roomCentroid } from '../roomPath';
	import RoomLayer from './RoomLayer.svelte';
	import DeskLayer from './DeskLayer.svelte';
	import RoomPopup from '../chrome/RoomPopup.svelte';
	import CellActionPopup from '../chrome/CellActionPopup.svelte';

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
		if (mode !== 'edit' || tool !== 'select') return;
		e.stopPropagation();
		e.preventDefault();
		if (e.button !== 0) return;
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
		if (!painting) return;
		const { gx, gy } = cellFromPointer(e);
		const key = cellKey(gx, gy);
		if (key !== paintLastKey && !paintBuf.includes(key)) {
			paintLastKey = key;
			paintBuf = [...paintBuf, key];
		}
	}

	function overlayUp() {
		if (!painting) return;
		const cells = paintBuf;
		painting = false;
		paintBuf = [];
		paintLastKey = '';
		if (cells.length > 0) onRoomPaint(cells);
	}

	function overlayContextMenu(e: MouseEvent) {
		if (mode !== 'edit' || tool !== 'select' || !selectedRoomId) return;
		e.preventDefault();
		const { gx, gy } = cellFromPointer(e);
		const key = cellKey(gx, gy);
		const room = floor.rooms.find((r) => r.id === selectedRoomId);
		if (room && room.cells.includes(key)) onRoomErase([key]);
	}

	function onStageClick(e: MouseEvent) {
		if (mode !== 'view') return;
		if ((e.target as HTMLElement).closest('[data-interactive]')) return;
		onEmptyClick();
	}

	const roomPopupStyle = $derived.by(() => {
		if (!selectedRoomId || !vp) return '';
		const room = floor.rooms.find((r) => r.id === selectedRoomId);
		if (!room) return '';
		const c = roomCentroid(room);
		const cx = c.cx * CELL_SIZE;
		const cy = c.cy * CELL_SIZE;
		const vb = vp.visibleBounds();
		const above = cy > (vb.minY + vb.maxY) / 2;
		const ty = above ? 'calc(-100% - 8px)' : '8px';
		return `left:${cx}px;top:${cy}px;transform:translate(-50%, ${ty});`;
	});

	const cellPopupStyle = $derived.by(() => {
		if (!cellPopup || !vp) return '';
		const cx = (cellPopup.gx + 0.5) * CELL_SIZE;
		const vb = vp.visibleBounds();
		const above = (cellPopup.gy + 0.5) * CELL_SIZE > (vb.minY + vb.maxY) / 2;
		const top = above ? cellPopup.gy * CELL_SIZE : (cellPopup.gy + 1) * CELL_SIZE;
		const ty = above ? 'calc(-100% - 4px)' : '4px';
		return `left:${cx}px;top:${top}px;transform:translate(-50%, ${ty});`;
	});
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
		{onDeskRemove}
		onClose={onEmptyClick}
	/>

	{#if mode === 'edit' && tool === 'select' && selectedRoomId && !cellPopup}
		{@const room = floor.rooms.find((r) => r.id === selectedRoomId)}
		{#if room}
			<div
				data-interactive
				class="pointer-events-auto absolute z-30"
				style={roomPopupStyle}
				onclick={(e) => e.stopPropagation()}
				role="presentation"
			>
				<RoomPopup
					{room}
					{recentColors}
					onRename={(name) => onRoomRename(room.id, name)}
					onColorChange={(c) => onRoomColorChange(room.id, c)}
					onDelete={() => onRoomRemove(room.id)}
					onClose={onEmptyClick}
				/>
			</div>
		{/if}
	{/if}

	{#if cellPopup}
		<div
			data-interactive
			class="pointer-events-auto absolute z-30"
			style={cellPopupStyle}
			onclick={(e) => e.stopPropagation()}
			role="presentation"
		>
			<CellActionPopup
				gx={cellPopup.gx}
				gy={cellPopup.gy}
				onAddDesk={() => onAddDeskAt(cellPopup!.gx, cellPopup!.gy)}
				onAddRoom={() => onAddRoomAt(cellPopup!.gx, cellPopup!.gy)}
				onClose={onCloseCellPopup}
			/>
		</div>
	{/if}
</div>