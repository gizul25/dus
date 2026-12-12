<script lang="ts">
	import { mapStore } from './store.svelte';
	import type { FilterKey } from './types';

	const opts: { key: FilterKey; label: string }[] = [
		{ key: 'occupation', label: 'Occupation' },
		{ key: 'temperature', label: 'Temperature' },
		{ key: 'light', label: 'Light' },
		{ key: 'humidity', label: 'Humidity' },
		{ key: 'errors', label: 'Errors' },
		{ key: 'warnings', label: 'Warnings' },
		{ key: 'usage', label: 'Usage' }
	];
</script>

<div class="flex flex-wrap gap-1 rounded-md border border-border bg-card p-1 text-xs">
	{#each opts as o (o.key)}
		<button
			type="button"
			class="rounded px-2 py-1 {mapStore.filter === o.key ? 'bg-primary text-primary-foreground' : 'hover:bg-muted'}"
			onclick={() => (mapStore.filter = o.key)}
		>{o.label}</button>
	{/each}
</div>