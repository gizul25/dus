<script lang="ts">
	import { viewStore } from '../store/view.svelte';
	import type { FilterKey } from '../types';
	import { scales, heatColor } from '../heatmap';

	const opts: { key: FilterKey; label: string }[] = [
		{ key: 'occupation', label: 'Occupation' },
		{ key: 'temperature', label: 'Temperature' },
		{ key: 'light', label: 'Light' },
		{ key: 'humidity', label: 'Humidity' },
		{ key: 'errors', label: 'Errors' },
		{ key: 'warnings', label: 'Warnings' },
		{ key: 'usage', label: 'Usage' }
	];

	const STEPS = 8;
</script>

<div class="flex flex-wrap items-center gap-2">
	<div class="flex flex-wrap gap-1 rounded-md border border-border bg-card p-1 text-xs">
		{#each opts as o (o.key)}
			<button
				type="button"
				class="rounded px-2 py-1 {viewStore.filter === o.key ? 'bg-primary text-primary-foreground' : 'hover:bg-muted'}"
				onclick={() => viewStore.setFilter(o.key)}
			>{o.label}</button>
		{/each}
	</div>

	<div class="flex items-center gap-2 rounded-md border border-border bg-card px-2 py-1 text-xs">
		{#if viewStore.filter === 'occupation'}
			<span class="flex items-center gap-1">
				<span class="h-2.5 w-2.5 rounded-sm" style="background:var(--chart-4)"></span>
				<span class="text-muted-foreground">Occupied</span>
			</span>
			<span class="flex items-center gap-1">
				<span class="h-2.5 w-2.5 rounded-sm" style="background:var(--chart-2)"></span>
				<span class="text-muted-foreground">Free</span>
			</span>
		{:else}
			{@const s = scales[viewStore.filter]}
			<span class="tabular-nums text-muted-foreground">{s.format(s.min)}</span>
			<div class="flex overflow-hidden rounded-sm">
				{#each Array(STEPS) as _, i (i)}
					{@const v = s.min + ((s.max - s.min) * i) / (STEPS - 1)}
					<span class="h-3 w-3" style={`background:${heatColor(v, s)}`}></span>
				{/each}
			</div>
			<span class="tabular-nums text-muted-foreground">{s.format(s.max)}</span>
		{/if}
	</div>
</div>