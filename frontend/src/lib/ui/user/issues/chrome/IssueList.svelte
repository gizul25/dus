<script lang="ts">
	import { issueStore } from '../store.svelte';
	import IssueRow from './IssueRow.svelte';

	let expandedId = $state<string | null>(null);

	function toggle(id: string) {
		expandedId = expandedId === id ? null : id;
	}
</script>

{#if issueStore.loading}
	<div class="rounded-md border border-border bg-card p-8 text-center text-sm text-muted-foreground">
		Loading issues…
	</div>
{:else if issueStore.error}
	<div class="rounded-md border border-border bg-card p-8 text-center text-sm text-destructive">
		{issueStore.error}
	</div>
{:else if issueStore.filtered.length === 0}
	<div class="rounded-md border border-border bg-card p-8 text-center text-sm text-muted-foreground">
		{issueStore.hasActiveFilter
			? 'No issues match the current filters.'
			: 'No issues reported yet.'}
	</div>
{:else}
	<div class="flex flex-col gap-2">
		{#each issueStore.filtered as issue (issue.id)}
			<IssueRow
				{issue}
				expanded={expandedId === issue.id}
				onToggle={() => toggle(issue.id)}
			/>
		{/each}
	</div>
{/if}