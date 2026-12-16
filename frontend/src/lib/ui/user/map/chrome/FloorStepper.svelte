<script lang="ts">
	import { mapStore } from '../store/map.svelte';

	const idx = $derived(mapStore.floorIndex);
	const total = $derived(mapStore.visibleFloors.length);
</script>

<div class="absolute right-2 top-2 z-20 flex flex-col items-center gap-0.5 rounded-md border border-border bg-card/90 p-1 text-[10px] shadow">
	<button
		type="button"
		class="h-6 w-6 rounded hover:bg-muted disabled:opacity-30"
		onclick={() => mapStore.stepFloor(-1)}
		disabled={total < 2}
		aria-label="Floor up"
	>▲</button>
	<span class="tabular-nums text-muted-foreground">{idx + 1}/{total}</span>
	<button
		type="button"
		class="h-6 w-6 rounded hover:bg-muted disabled:opacity-30"
		onclick={() => mapStore.stepFloor(1)}
		disabled={total < 2}
		aria-label="Floor down"
	>▼</button>
</div>