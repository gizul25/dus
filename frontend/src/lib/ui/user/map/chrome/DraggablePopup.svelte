<script lang="ts">
	import { getViewportCtx } from '../store/viewportContext';

	interface Props {
		anchorX: number;
		anchorY: number;
		anchorTransform?: string;
		children: import('svelte').Snippet;
	}

	let { anchorX, anchorY, anchorTransform = 'translate(-50%, 0)', children }: Props = $props();

	const vp = getViewportCtx();

	let offset = $state({ x: 0, y: 0 });
	let dragging = $state(false);
	let dragStart = $state<{ px: number; py: number; ox: number; oy: number } | null>(null);

	function onPointerDown(e: PointerEvent) {
		if (!vp) return;
		const target = e.target as HTMLElement;
		if (!target.closest('[data-drag-handle]')) return;
		if (target.closest('[data-no-drag]')) return;
		e.stopPropagation();
		e.preventDefault();
		const p = vp.toStage(e);
		dragStart = { px: p.x, py: p.y, ox: offset.x, oy: offset.y };
		dragging = true;
		window.addEventListener('pointermove', onMove);
		window.addEventListener('pointerup', onUp, { once: true });
	}

	function onMove(e: PointerEvent) {
		if (!dragStart || !vp) return;
		const p = vp.toStage(e);
		offset = {
			x: dragStart.ox + (p.x - dragStart.px),
			y: dragStart.oy + (p.y - dragStart.py)
		};
	}

	function onUp() {
		window.removeEventListener('pointermove', onMove);
		dragStart = null;
		dragging = false;
	}

	$effect(() => {
		return () => {
			window.removeEventListener('pointermove', onMove);
			window.removeEventListener('pointerup', onUp);
		};
	});
</script>

<div
	class="absolute z-30"
	style="left:{anchorX + offset.x}px;top:{anchorY + offset.y}px;transform:{anchorTransform};"
	data-interactive
	onpointerdown={onPointerDown}
	onclick={(e) => e.stopPropagation()}
	class:select-none={dragging}
	role="presentation"
>
	{@render children()}
</div>