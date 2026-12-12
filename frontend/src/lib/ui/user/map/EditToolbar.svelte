<script lang="ts">
	import { Button } from '#lib/components/ui/button';
	import { mapStore } from './store.svelte';
	import type { EditTool } from './types';

	const tools: { key: EditTool; label: string }[] = [
		{ key: 'pan', label: 'Pan' },
		{ key: 'select', label: 'Select' },
		{ key: 'paint', label: 'Paint room' },
		{ key: 'erase', label: 'Erase' }
	];
</script>

<div class="flex flex-wrap items-center gap-1">
	{#each tools as t (t.key)}
		<Button size="sm" variant={mapStore.tool === t.key ? 'default' : 'outline'} onclick={() => (mapStore.tool = t.key)}>
			{t.label}
		</Button>
	{/each}
	<div class="h-5 w-px bg-border"></div>
	<Button size="sm" variant="outline" onclick={() => mapStore.addDesk()}>+ Desk</Button>
	<Button size="sm" variant="outline" onclick={() => mapStore.addFloor()}>+ Floor</Button>
	{#if mapStore.floors.length > 1}
		<Button size="sm" variant="ghost" onclick={() => mapStore.removeFloor(mapStore.currentFloorId)}>− Floor</Button>
	{/if}
</div>