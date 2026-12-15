<script lang="ts">
	import Button from '#lib/components/ui/button/button.svelte';
	import { issueStore } from '../store.svelte';
	import type { Severity } from '../types';

	const severities: { value: Severity | null; label: string }[] = [
		{ value: null, label: 'All severities' },
		{ value: 'info', label: 'Info' },
		{ value: 'warning', label: 'Warning' },
		{ value: 'error', label: 'Error' },
		{ value: 'fatal', label: 'Fatal' },
		{ value: 'user-reported', label: 'User-reported' }
	];

	const states: { value: 'all' | 'open' | 'resolved'; label: string }[] = [
		{ value: 'all', label: 'All states' },
		{ value: 'open', label: 'Open' },
		{ value: 'resolved', label: 'Resolved' }
	];
</script>

<p class="text-[11px] text-muted-foreground">
	Click an issue to see its description.
</p>

<div class="flex flex-wrap items-center gap-2 rounded-md border border-border bg-card p-2 text-xs">
	<select
		value={issueStore.filter.deskId ?? ''}
		onchange={(e) => issueStore.setFilter({ deskId: e.currentTarget.value || null })}
		class="h-8 rounded border border-border bg-background px-2 text-xs"
	>
		<option value="">All desks</option>
		{#each issueStore.desks as d (d.id)}
			<option value={d.id}>{d.name}</option>
		{/each}
	</select>

	<select
		value={issueStore.filter.reporterId ?? ''}
		onchange={(e) => issueStore.setFilter({ reporterId: e.currentTarget.value || null })}
		class="h-8 rounded border border-border bg-background px-2 text-xs"
	>
		<option value="">All reporters</option>
		{#each issueStore.reporterOptions as r (r.id)}
			<option value={r.id}>{r.name}</option>
		{/each}
		<option value="system">System</option>
	</select>

	<select
		value={issueStore.filter.severity ?? ''}
		onchange={(e) =>
			issueStore.setFilter({ severity: (e.currentTarget.value as Severity) || null })}
		class="h-8 rounded border border-border bg-background px-2 text-xs"
	>
		{#each severities as s (s.label)}
			<option value={s.value ?? ''}>{s.label}</option>
		{/each}
	</select>

	<select
		value={issueStore.filter.state}
		onchange={(e) =>
			issueStore.setFilter({
				state: e.currentTarget.value as 'all' | 'open' | 'resolved'
			})}
		class="h-8 rounded border border-border bg-background px-2 text-xs"
	>
		{#each states as s (s.label)}
			<option value={s.value}>{s.label}</option>
		{/each}
	</select>

	{#if issueStore.hasActiveFilter}
		<Button size="sm" variant="ghost" onclick={() => issueStore.clearFilter()}>Clear</Button>
	{/if}
</div>