<script lang="ts">
	import { onMount } from 'svelte';
	import { CELL_SIZE, ZOOM_MIN, ZOOM_MAX } from '../constants';
	import { setViewportCtx } from '../store/viewportContext';
	import type { Bounds } from '../types';
	import ViewControls from '../chrome/ViewControls.svelte';

	interface Props {
		minScale?: number;
		maxScale?: number;
		defaultScale?: number | 'fit';
		focusBounds?: Bounds;
		showGrid?: boolean;
		autoFit?: boolean;
		children: import('svelte').Snippet;
		onCenterChange?: (px: number, py: number) => void;
	}

	let {
		minScale = ZOOM_MIN,
		maxScale = ZOOM_MAX,
		defaultScale = 1,
		focusBounds,
		showGrid = true,
		autoFit = false,
		children,
		onCenterChange
	}: Props = $props();

	let el: HTMLDivElement | null = $state(null);
	let vw = $state(0);
	let vh = $state(0);
	let scale = $state(1);
	let panX = $state(0);
	let panY = $state(0);
	let initialized = $state(false);
	let panning = $state(false);
	let startX = 0, startY = 0, startPanX = 0, startPanY = 0;
	let lastFocusKey = '';

	function clampScale(s: number) {
		return Math.max(minScale, Math.min(maxScale, s));
	}

	function applyFocus() {
		if (!vw || !vh) {
			return;
		}
		if (focusBounds) {
			const w = focusBounds.maxX - focusBounds.minX;
			const h = focusBounds.maxY - focusBounds.minY;
			const fit = defaultScale === 'fit' ? Math.min(1, vw / w, vh / h) : defaultScale;
			scale = clampScale(fit);
			const cx = (focusBounds.minX + focusBounds.maxX) / 2;
			const cy = (focusBounds.minY + focusBounds.maxY) / 2;
			panX = vw / 2 - cx * scale;
			panY = vh / 2 - cy * scale;
			lastFocusKey = `${focusBounds.minX},${focusBounds.minY},${focusBounds.maxX},${focusBounds.maxY}`;
		} else {
			scale = clampScale(defaultScale === 'fit' ? 1 : defaultScale);
			panX = vw / 2;
			panY = vh / 2;
		}
	}

	function updateSize() {
		if (!el) {
			return;
		}
		vw = el.clientWidth;
		vh = el.clientHeight;
		if (!initialized && vw > 0 && vh > 0) {
			applyFocus();
			initialized = true;
		}
	}

	onMount(() => {
		updateSize();
		const ro = new ResizeObserver(updateSize);
		if (el) {
			ro.observe(el);
		}
		return () => ro.disconnect();
	});

	$effect(() => {
		const w = vw;
		const h = vh;
		if (!initialized && w > 0 && h > 0) {
			applyFocus();
			initialized = true;
			return;
		}
		if (autoFit && initialized && focusBounds) {
			const key = `${focusBounds.minX},${focusBounds.minY},${focusBounds.maxX},${focusBounds.maxY}`;
			if (key !== lastFocusKey) {
				applyFocus();
			}
		}
	});

	$effect(() => {
		if (onCenterChange && initialized) {
			onCenterChange((vw / 2 - panX) / scale, (vh / 2 - panY) / scale);
		}
	});

	function onPointerDown(e: PointerEvent) {
		if (e.button !== 0)  {
			return;
		}
		if ((e.target as HTMLElement).closest('[data-interactive]')) {
			return;
		}
		panning = true;
		startX = e.clientX;
		startY = e.clientY;
		startPanX = panX;
		startPanY = panY;
		(e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
	}

	function onPointerMove(e: PointerEvent) {
		if (!panning) {
			return;
		}
		panX = startPanX + (e.clientX - startX);
		panY = startPanY + (e.clientY - startY);
	}

	function onPointerUp() {
		panning = false;
	}

	function zoomAt(factor: number, mx: number, my: number) {
		const ns = clampScale(scale * factor);
		if (ns === scale) {
			return;
		}
		const sx = (mx - panX) / scale;
		const sy = (my - panY) / scale;
		scale = ns;
		panX = mx - sx * ns;
		panY = my - sy * ns;
	}

	function onWheel(e: WheelEvent) {
		if (!el) {
			return;
		}
		e.preventDefault();
		const rect = el.getBoundingClientRect();
		zoomAt(e.deltaY < 0 ? 1.1 : 1 / 1.1, e.clientX - rect.left, e.clientY - rect.top);
	}

	const toStage = (e: PointerEvent | MouseEvent) => {
		if (!el) {
			return { x: 0, y: 0 };
		}
		const rect = el.getBoundingClientRect();
		return {
			x: (e.clientX - rect.left - panX) / scale,
			y: (e.clientY - rect.top - panY) / scale
		};
	};
	const isPanning = () => panning;
	const visibleBounds = (): Bounds => ({
		minX: -panX / scale,
		minY: -panY / scale,
		maxX: (vw - panX) / scale,
		maxY: (vh - panY) / scale
	});
	const zoomIn = () => zoomAt(1.25, vw / 2, vh / 2);
	const zoomOut = () => zoomAt(1 / 1.25, vw / 2, vh / 2);
	const fit = () => applyFocus();

	setViewportCtx({
		toStage,
		isPanning,
		scale: () => scale,
		panX: () => panX,
		panY: () => panY,
		visibleBounds,
		zoomIn,
		zoomOut,
		fit
	});

	const cursor = $derived(panning ? 'cursor-grabbing' : 'cursor-grab');
	const cellPx = $derived(CELL_SIZE * scale);
	const showGridNow = $derived(showGrid && scale >= 0.3);
	const gridBgPos = $derived(cellPx > 0 ? `${panX % cellPx}px ${panY % cellPx}px` : '0px 0px');
</script>

<div
	bind:this={el}
	class="relative h-full w-full touch-none overflow-hidden {cursor}"
	role="presentation"
	onpointerdown={onPointerDown}
	onpointermove={onPointerMove}
	onpointerup={onPointerUp}
	onpointercancel={onPointerUp}
	onwheel={onWheel}
>
	{#if showGridNow}
		<div
			class="pointer-events-none absolute inset-0"
			style="background-image: linear-gradient(to right, color-mix(in oklch, var(--border) 70%, transparent) 1px, transparent 1px), linear-gradient(to bottom, color-mix(in oklch, var(--border) 70%, transparent) 1px, transparent 1px); background-size: {cellPx}px {cellPx}px; background-position: {gridBgPos};"
		></div>
	{/if}

	<div
		class="absolute left-0 top-0 origin-top-left will-change-transform"
		style="transform: translate({panX}px, {panY}px) scale({scale});"
	>
		{@render children()}
	</div>

	<ViewControls />
</div>