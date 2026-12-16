<script lang="ts">
	import type { Desk, EditTool, FilterKey, Floor } from '../types';
	import { MIN_DESK_SIZE } from '../constants';
	import { deskColor, deskValue, scales } from '../heatmap';
	import { getViewportCtx } from '../store/viewportContext';
	import { viewStore } from '../store/view.svelte';

	interface Props {
		floor: Floor;
		filter: FilterKey;
		mode: 'mini' | 'view' | 'edit';
		tool: EditTool;
		selectedDeskId: string | null;
		onDeskClick: (id: string) => void;
		onDeskUpdate: (id: string, patch: Partial<Desk>) => void;
	}

	let { floor, filter, mode, tool, selectedDeskId, onDeskClick, onDeskUpdate }: Props = $props();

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
		rotation: number;
	} | null>(null);
	let resizeState = $state<{ px: number; py: number; pw: number; ph: number } | null>(null);

	let suppressClick = false;

	$effect(() => {
		viewStore.deskInteracting = !!(drag || resize);
		return () => {
			viewStore.deskInteracting = false;
		};
	});

	function deskDown(e: PointerEvent, desk: Desk) {
		if (mode !== 'edit' || tool !== 'select' || !vp) {
			return;
		}
		e.stopPropagation();
		e.preventDefault();
		const p = vp.toStage(e);
		drag = { id: desk.id, startX: p.x, startY: p.y, origPx: desk.px, origPy: desk.py, moved: false };
		window.addEventListener('pointermove', onDragMove);
		window.addEventListener('pointerup', onDragUp, { once: true });
	}

	function onDragMove(e: PointerEvent) {
		if (!drag || !vp) {
			return;
		}
		const p = vp.toStage(e);
		const dx = p.x - drag.startX;
		const dy = p.y - drag.startY;
		if (Math.abs(dx) > 1 || Math.abs(dy) > 1) {
			drag.moved = true;
		}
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
		if (!vp) {
			return;
		}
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
			origPh: desk.ph,
			rotation: desk.rotation
		};
		window.addEventListener('pointermove', onResizeMove);
		window.addEventListener('pointerup', onResizeUp, { once: true });
	}

	function onResizeMove(e: PointerEvent) {
		if (!resize || !vp) {
			return;
		}
		const p = vp.toStage(e);

		const θ = (resize.rotation * Math.PI) / 180;
		const cos = Math.cos(θ);
		const sin = Math.sin(θ);

		const oldCx = resize.origPx + resize.origPw / 2;
		const oldCy = resize.origPy + resize.origPh / 2;

		const rx = p.x - oldCx;
		const ry = p.y - oldCy;
		const localX = rx * cos + ry * sin;
		const localY = -rx * sin + ry * cos;

		let newPw = resize.origPw;
		let newPh = resize.origPh;
		let newCx = oldCx;
		let newCy = oldCy;

		if (resize.edge === 'e') {
			newPw = Math.max(MIN_DESK_SIZE, localX * 2);
			const wx = oldCx - (resize.origPw / 2) * cos;
			const wy = oldCy - (resize.origPw / 2) * sin;
			newCx = wx + (newPw / 2) * cos;
			newCy = wy + (newPw / 2) * sin;
		} else if (resize.edge === 'w') {
			newPw = Math.max(MIN_DESK_SIZE, -localX * 2);
			const ex = oldCx + (resize.origPw / 2) * cos;
			const ey = oldCy + (resize.origPw / 2) * sin;
			newCx = ex - (newPw / 2) * cos;
			newCy = ey - (newPw / 2) * sin;
		} else if (resize.edge === 'n') {
			newPh = Math.max(MIN_DESK_SIZE, -localY * 2);
			const bx = oldCx - (resize.origPh / 2) * sin;
			const by = oldCy + (resize.origPh / 2) * cos;
			newCx = bx + (newPh / 2) * sin;
			newCy = by - (newPh / 2) * cos;
		} else if (resize.edge === 's') {
			newPh = Math.max(MIN_DESK_SIZE, localY * 2);
			const tx = oldCx + (resize.origPh / 2) * sin;
			const ty = oldCy - (resize.origPh / 2) * cos;
			newCx = tx - (newPh / 2) * sin;
			newCy = ty + (newPh / 2) * cos;
		}

		resizeState = {
			px: Math.round(newCx - newPw / 2),
			py: Math.round(newCy - newPh / 2),
			pw: Math.round(newPw),
			ph: Math.round(newPh)
		};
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
		if (suppressClick) {
			return;
		}
		if (mode === 'mini') {
			return;
		}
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

	function cursorFor(rotation: number, axis: 'x' | 'y'): string {
		const angle = axis === 'x' ? rotation : rotation + 90;
		const a = ((angle % 180) + 180) % 180;
		if (a < 22.5 || a >= 157.5) {
			return 'ew-resize';
		}
		if (a < 67.5) {
			return 'nwse-resize';
		}
		if (a < 112.5) {
			return 'ns-resize';
		}
		return 'nesw-resize';
	}

	function handlePos(desk: Desk, edge: Edge): { x: number; y: number } {
		const w = dispPw(desk);
		const h = dispPh(desk);
		const θ = (desk.rotation * Math.PI) / 180;
		const cos = Math.cos(θ);
		const sin = Math.sin(θ);
		const cx = w / 2;
		const cy = h / 2;
		if (edge === 'e') {
			return { x: cx + (w / 2) * cos, y: cy + (w / 2) * sin };
		}
		if (edge === 'w') {
			return { x: cx - (w / 2) * cos, y: cy - (w / 2) * sin };
		}
		if (edge === 'n') {
			return { x: cx + (h / 2) * sin, y: cy - (h / 2) * cos };
		}
		return { x: cx - (h / 2) * sin, y: cy + (h / 2) * cos };
	}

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
	{@const showHandles = mode === 'edit' && tool === 'select' && desk.id === selectedDeskId && !resize}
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

		{#if showHandles}
			{#each ['n', 'e', 's', 'w'] as const as edge (edge)}
				{@const pos = handlePos(desk, edge)}
				{@const cur = cursorFor(desk.rotation, edge === 'e' || edge === 'w' ? 'x' : 'y')}
				<div
					role="presentation"
					data-interactive
					class="pointer-events-auto absolute h-3 w-3 rounded-full border border-background bg-primary shadow"
					style="left:{pos.x}px;top:{pos.y}px;transform:translate(-50%,-50%);cursor:{cur};"
					onpointerdown={(e) => startEdgeResize(e, desk, edge)}
				></div>
			{/each}
		{/if}
	</div>
{/each}