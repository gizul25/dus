<script lang="ts">
	import { mapStore } from '../store/map.svelte';
</script>

<select
	value={mapStore.currentFloorId}
	onchange={(e) => mapStore.setFloor(e.currentTarget.value)}
	class="h-8 min-w-40 rounded border border-border bg-background px-2 text-xs"
	aria-label="Floor"
>
	{#each mapStore.visibleFloors as f (f.id)}
		<option value={f.id}>{f.name}</option>
	{/each}
</select>