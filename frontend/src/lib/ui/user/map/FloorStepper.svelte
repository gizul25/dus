<script lang="ts">
	import { mapStore } from './store.svelte';

	const idx = $derived(mapStore.floorIndex);
	const total = $derived(mapStore.visibleFloors.length);
	const name = $derived(mapStore.currentFloor?.name ?? '—');
</script>

<div class="absolute bottom-2 right-2 z-20 flex flex-col items-center gap-1 rounded-md border border-border bg-card/90 p-1 text-[10px] shadow">
	<button type="button" class="h-6 w-6 rounded hover:bg-muted" onclick={() => mapStore.stepFloor(-1)} disabled={total < 2} aria-label="Next floor up">▲</button>
	<span class="max-w-[90px] truncate text-center font-semibold">{name}</span>
	<span class="text-muted-foreground">{idx + 1}/{total}</span>
	<button type="button" class="h-6 w-6 rounded hover:bg-muted" onclick={() => mapStore.stepFloor(1)} disabled={total < 2} aria-label="Next floor down">▼</button>
</div>