<script lang="ts">
	import { mapStore } from '../store/map.svelte';
</script>

<div class="flex flex-col gap-1 rounded-md border border-border bg-card p-1 text-xs">
	{#each mapStore.visibleFloors as f (f.id)}
		<button
			type="button"
			class="rounded px-2 py-1 text-left {f.id === mapStore.currentFloorId ? 'bg-primary text-primary-foreground' : 'hover:bg-muted'}"
			onclick={() => mapStore.setFloor(f.id)}
		>{f.name}</button>
	{/each}
</div>