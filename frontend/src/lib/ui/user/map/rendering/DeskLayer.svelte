<script lang="ts">
	import type { Desk, EditTool, FilterKey, Floor } from '../types';
	import { MIN_DESK_SIZE } from '../constants';
	import { deskColor, deskValue, scales } from '../heatmap';
	import { getViewportCtx } from '../store/viewportContext';
	import DeskPopup from '../chrome/DeskPopup.svelte';

	interface Props {
		floor: Floor;
		filter: FilterKey;
		mode: 'mini' | 'view' | 'edit';
		tool: EditTool;
		selectedDeskId: string | null;
		onDeskClick: (id: string) => void;
		onDeskUpdate: (id: string, patch: Partial<Desk>) => void;
		onDeskRemove: (id: string) => void;
		onClose: () => void;
	}

	let { floor, filter, mode, tool, selectedDeskId, onDeskClick, onDeskUpdate, onDeskRemove, onClose }: Props = $props();

	const vp = getViewportCtx();

	let drag = $state<{
		id: string;
		startX: number;
		startY: number;
		origPx: number;
		origPy: number;
		moved: boolean;
	} | null>(null);
	let dragPos = $state<{ px: number; py: number } | null>(null);

	type Edge = 'n' | 'e' | 's' | 'w';
	let resize = $state<{
		id: string;
		edge: Edge;
		startX: number;
		startY: number;
		origPx: number;
		origPy: number;
		origPw: number;
		origPh: number;
	} | null>(null);
	let resizeState = $state<{ px: number; py: number; pw: number; ph: number } | null>(null);

	let suppressClick = false;

	function deskDown(e: PointerEvent, desk: Desk) {
		if (mode !== 'edit' || tool !== 'select' || !vp) return;
		e.stopPropagation();
		e.preventDefault();
		const p = vp.toStage(e);
		drag = { id: desk.id, startX: p.x, startY: p.y, origPx: desk.px, origPy: desk.py, moved: false };
		window.addEventListener('pointermove', onDragMove);
		window.addEventListener('pointerup', onDragUp, { once: true });
	}

	function onDragMove(e: PointerEvent) {
		if (!drag || !vp) return;
		const p = vp.toStage(e);
		const dx = p.x - drag.startX;
		const dy = p.y - drag.startY;
		if (Math.abs(dx) > 1 || Math.abs(dy) > 1) drag.moved = true;
		dragPos = { px: Math.round(drag.origPx + dx), py: Math.round(drag.origPy + dy) };
	}

	function onDragUp() {
		window.removeEventListener('pointermove', onDragMove);
		if (drag && dragPos && drag.moved) {
			onDeskUpdate(drag.id, { px: dragPos.px, py: dragPos.py });
			suppressClick = true;
			setTimeout(() => { suppressClick = false; }, 0);
		}
		drag = null;
		dragPos = null;
	}

	function startEdgeResize(e: PointerEvent, desk: Desk, edge: Edge) {
		if (!vp) return;
		e.stopPropagation();
		e.preventDefault();
		const p = vp.toStage(e);
		resize = {
			id: desk.id,
			edge,
			startX: p.x,
			startY: p.y,
			origPx: desk.px,
			origPy: desk.py,
			origPw: desk.pw,
			origPh: desk.ph
		};
		window.addEventListener('pointermove', onResizeMove);
		window.addEventListener('pointerup', onResizeUp, { once: true });
	}

	function onResizeMove(e: PointerEvent) {
		if (!resize || !vp) return;
		const p = vp.toStage(e);
		const dx = p.x - resize.startX;
		const dy = p.y - resize.startY;
		let px = resize.origPx, py = resize.origPy;
		let pw = resize.origPw, ph = resize.origPh;
		if (resize.edge === 'w') {
			px = Math.round(resize.origPx + dx);
			pw = Math.round(resize.origPw - dx);
			if (pw < MIN_DESK_SIZE) { pw = MIN_DESK_SIZE; px = resize.origPx + resize.origPw - MIN_DESK_SIZE; }
		} else if (resize.edge === 'e') {
			pw = Math.round(Math.max(MIN_DESK_SIZE, resize.origPw + dx));
		} else if (resize.edge === 'n') {
			py = Math.round(resize.origPy + dy);
			ph = Math.round(resize.origPh - dy);
			if (ph < MIN_DESK_SIZE) { ph = MIN_DESK_SIZE; py = resize.origPy + resize.origPh - MIN_DESK_SIZE; }
		} else if (resize.edge === 's') {
			ph = Math.round(Math.max(MIN_DESK_SIZE, resize.origPh + dy));
		}
		resizeState = { px, py, pw, ph };
	}

	function onResizeUp() {
		window.removeEventListener('pointermove', onResizeMove);
		if (resize && resizeState) {
			onDeskUpdate(resize.id, resizeState);
		}
		resize = null;
		resizeState = null;
	}

	function deskClick(e: MouseEvent, desk: Desk) {
		e.stopPropagation();
		if (suppressClick) return;
		if (mode === 'mini') return;
		onDeskClick(desk.id);
	}

	function dispPx(d: Desk) { return drag?.id === d.id && dragPos ? dragPos.px : (resize?.id === d.id && resizeState ? resizeState.px : d.px); }
	function dispPy(d: Desk) { return drag?.id === d.id && dragPos ? dragPos.py : (resize?.id === d.id && resizeState ? resizeState.py : d.py); }
	function dispPw(d: Desk) { return resize?.id === d.id && resizeState ? resizeState.pw : d.pw; }
	function dispPh(d: Desk) { return resize?.id === d.id && resizeState ? resizeState.ph : d.ph; }

	const visible = $derived.by(() => {
		const vb = vp ? vp.visibleBounds() : { minX: -Infinity, minY: -Infinity, maxX: Infinity, maxY: Infinity };
		return floor.desks.filter((d) =>
			d.px < vb.maxX && d.px + d.pw > vb.minX && d.py < vb.maxY && d.py + d.ph > vb.minY
		);
	});

	const showPopup = (desk: Desk) =>
		desk.id === selectedDeskId && mode !== 'mini' && !drag && !resize;

	const popupAbove = (desk: Desk) => {
		const vb = vp ? vp.visibleBounds() : { minY: 0, maxY: 1000 };
		return dispPy(desk) + dispPh(desk) / 2 > (vb.minY + vb.maxY) / 2;
	};

	$effect(() => {
		return () => {
			window.removeEventListener('pointermove', onDragMove);
			window.removeEventListener('pointerup', onDragUp);
			window.removeEventListener('pointermove', onResizeMove);
			window.removeEventListener('pointerup', onResizeUp);
		};
	});
</script>

{#each visible as desk (desk.id)}
	{@const x = dispPx(desk)}
	{@const y = dispPy(desk)}
	{@const w = dispPw(desk)}
	{@const h = dispPh(desk)}
	{@const above = popupAbove(desk)}
	<div
		class="pointer-events-none absolute"
		style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;"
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
			></button>
		</div>

		{#if mode !== 'mini'}
			<div class="pointer-events-none absolute inset-0 flex flex-col items-center justify-center overflow-hidden px-0.5 text-center text-[9px] font-semibold text-white drop-shadow-[0_1px_1px_rgba(0,0,0,0.85)]">
				<span class="truncate whitespace-nowrap">{desk.name}</span>
				{#if filter !== 'occupation'}
					<span class="truncate whitespace-nowrap font-mono">
						{scales[filter].format(deskValue(desk, filter))}
					</span>
				{/if}
			</div>
		{/if}

		{#if mode === 'edit' && tool === 'select' && desk.id === selectedDeskId && desk.rotation === 0 && !resize}
			<div class="pointer-events-auto absolute left-0 right-0 top-0 h-2 -translate-y-1/2 cursor-ns-resize bg-primary/60" data-interactive role="presentation" onpointerdown={(e) => startEdgeResize(e, desk, 'n')}></div>
			<div class="pointer-events-auto absolute left-0 right-0 bottom-0 h-2 translate-y-1/2 cursor-ns-resize bg-primary/60" data-interactive role="presentation" onpointerdown={(e) => startEdgeResize(e, desk, 's')}></div>
			<div class="pointer-events-auto absolute top-0 bottom-0 left-0 w-2 -translate-x-1/2 cursor-ew-resize bg-primary/60" data-interactive role="presentation" onpointerdown={(e) => startEdgeResize(e, desk, 'w')}></div>
			<div class="pointer-events-auto absolute top-0 bottom-0 right-0 w-2 translate-x-1/2 cursor-ew-resize bg-primary/60" data-interactive role="presentation" onpointerdown={(e) => startEdgeResize(e, desk, 'e')}></div>
		{/if}

		{#if showPopup(desk)}
			<div
				data-interactive
				class="pointer-events-auto absolute left-1/2 z-30 -translate-x-1/2 {above ? 'bottom-full mb-2' : 'top-full mt-2'}"
				onclick={(e) => e.stopPropagation()}
				role="presentation"
			>
				<DeskPopup
					{desk}
					editable={mode === 'edit'}
					onRotate={(deg) => onDeskUpdate(desk.id, { rotation: deg })}
					onDelete={() => onDeskRemove(desk.id)}
					onClose={onClose}
				/>
			</div>
		{/if}
	</div>
{/each}