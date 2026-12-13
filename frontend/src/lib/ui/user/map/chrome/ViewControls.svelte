<script lang="ts">
	import { getViewportCtx } from '../store/viewportContext';

	const vp = getViewportCtx();
</script>

{#if vp}
	<div class="absolute bottom-2 left-2 z-20 flex flex-col gap-0.5 rounded-md border border-border bg-card/90 p-1 text-xs shadow">
		<button
			type="button"
			class="h-6 w-6 rounded hover:bg-muted"
			onclick={() => vp.zoomIn()}
			aria-label="Zoom in"
		>+</button>
		<button
			type="button"
			class="h-6 w-6 rounded hover:bg-muted"
			onclick={() => vp.zoomOut()}
			aria-label="Zoom out"
		>−</button>
		<button
			type="button"
			class="h-6 w-6 rounded hover:bg-muted"
			onclick={() => vp.fit()}
			aria-label="Fit to content"
			title="Fit"
		>⤢</button>
	</div>
{/if}