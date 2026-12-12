<script lang="ts">
	import { onMount } from 'svelte';
	import { STAGE_WIDTH, STAGE_HEIGHT } from './types';
	import { setViewportCtx } from './viewportContext';

	interface Props {
		minScale?: number;
		maxScale?: number;
		defaultScale?: number | 'fit';
		children: import('svelte').Snippet;
	}
	let { minScale = 0.25, maxScale = 4, defaultScale = 'fit', children }: Props = $props();

	let el: HTMLDivElement | null = $state(null);
	let vw = $state(0);
	let vh = $state(0);
	let scale = $state(1);
	let panX = $state(0);
	let panY = $state(0);
	let initialized = $state(false);
	let panning = $state(false);
	let startX = 0, startY = 0, startPanX = 0, startPanY = 0;

	function clampScale(s: number) { return Math.max(minScale, Math.min(maxScale, s)); }

	function fitScale() {
		if (!vw || !vh) return 1;
		return Math.min(vw / STAGE_WIDTH, vh / STAGE_HEIGHT);
	}

	function center() {
		const sw = STAGE_WIDTH * scale;
		const sh = STAGE_HEIGHT * scale;
		panX = (vw - sw) / 2;
		panY = (vh - sh) / 2;
	}

	function clampPan(x: number, y: number) {
		const sw = STAGE_WIDTH * scale;
		const sh = STAGE_HEIGHT * scale;
		// allow a bit of slack so users can nudge the map off-center a little
		const slackX = Math.max(0, vw - sw) / 2 + 50;
		const slackY = Math.max(0, vh - sh) / 2 + 50;
		return {
			x: Math.max(-sw + 100, Math.min(vw - 100, x)),
			y: Math.max(-sh + 100, Math.min(vh - 100, y))
		};
	}

	function updateSize() {
		if (!el) return;
		vw = el.clientWidth;
		vh = el.clientHeight;
		if (!initialized && vw > 0 && vh > 0) {
			scale = clampScale(defaultScale === 'fit' ? fitScale() : defaultScale);
			center();
			initialized = true;
		}
	}

	onMount(() => {
		updateSize();
		const ro = new ResizeObserver(updateSize);
		if (el) ro.observe(el);
		return () => ro.disconnect();
	});

	function onPointerDown(e: PointerEvent) {
		if (e.button !== 0) return;
		if ((e.target as HTMLElement).closest('[data-interactive]')) return;
		panning = true;
		startX = e.clientX;
		startY = e.clientY;
		startPanX = panX;
		startPanY = panY;
		(e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
	}

	function onPointerMove(e: PointerEvent) {
		if (!panning) return;
		const c = clampPan(startPanX + e.clientX - startX, startPanY + e.clientY - startY);
		panX = c.x;
		panY = c.y;
	}

	function onPointerUp() { panning = false; }

	function onWheel(e: WheelEvent) {
		if (!el) return;
		e.preventDefault();
		const rect = el.getBoundingClientRect();
		const mx = e.clientX - rect.left;
		const my = e.clientY - rect.top;
		const factor = e.deltaY < 0 ? 1.1 : 1 / 1.1;
		const ns = clampScale(scale * factor);
		if (ns === scale) return;
		// keep the point under the cursor fixed
		const sx = (mx - panX) / scale;
		const sy = (my - panY) / scale;
		scale = ns;
		panX = mx - sx * ns;
		panY = my - sy * ns;
		const c = clampPan(panX, panY);
		panX = c.x;
		panY = c.y;
	}

	const toStage = (e: PointerEvent | MouseEvent) => {
		if (!el) return { x: 0, y: 0 };
		const rect = el.getBoundingClientRect();
		return {
			x: (e.clientX - rect.left - panX) / scale,
			y: (e.clientY - rect.top - panY) / scale
		};
	};
	const isPanning = () => panning;

	$effect(() => {
		setViewportCtx({ toStage, isPanning });
	});

	const cursor = $derived(panning ? 'cursor-grabbing' : 'cursor-grab');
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
	<div
		class="absolute left-0 top-0 origin-top-left will-change-transform"
		style="width:{STAGE_WIDTH}px;height:{STAGE_HEIGHT}px;transform:translate({panX}px,{panY}px) scale({scale});"
	>
		{@render children()}
	</div>
</div>