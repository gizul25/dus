<script lang="ts">
	import Button from '#lib/components/ui/button/button.svelte';
	import type { Issue } from '../types';
	import { issueStore } from '../store.svelte';
	import SeverityBadge from './SeverityBadge.svelte';

	interface Props {
		issue: Issue;
		expanded: boolean;
		onToggle: () => void;
	}

	let { issue, expanded, onToggle }: Props = $props();

	let resolving = $state(false);
	let error = $state('');

	const isResolved = $derived(issue.resolved_at !== null);
	const createdAgo = $derived(formatAgo(issue.created_at));
	const resolvedAgo = $derived(issue.resolved_at ? formatAgo(issue.resolved_at) : null);
	const canResolve = $derived(issueStore.canResolve(issue));
	const canAttempt = $derived(issueStore.currentUser === null || canResolve);

	function formatAgo(iso: string): string {
		const ms = Date.now() - new Date(iso).getTime();
		const min = Math.floor(ms / 60_000);
		if (min < 1) {
			return 'just now';
		}
		if (min < 60) {
			return `${min}m ago`;
		}
		const hr = Math.floor(min / 60);
		if (hr < 24) {
			return `${hr}h ago`;
		}
		const d = Math.floor(hr / 24);
		return `${d}d ago`;
	}

	async function resolve(e: MouseEvent) {
		e.stopPropagation();
		resolving = true;
		error = '';
		try {
			await issueStore.resolve(issue.id);
		} catch (err) {
			error = err instanceof Error ? err.message : 'Failed to resolve';
		} finally {
			resolving = false;
		}
	}
</script>

<div class="rounded-md border border-border bg-card transition-colors {isResolved ? 'opacity-70' : ''}">
	<div class="flex items-center gap-3 p-3">
		<button
			type="button"
			class="flex min-w-0 flex-1 items-center gap-3 text-left"
			onclick={onToggle}
			aria-expanded={expanded}
		>
			<SeverityBadge severity={issue.severity} />
			<div class="min-w-0 flex-1">
				<div class="flex flex-wrap items-baseline gap-2">
					<span class="truncate text-sm font-medium">
						{issue.title ?? issue.error_code ?? '(no title)'}
					</span>
					{#if issue.error_code !== null && issue.title}
						<span class="font-mono text-[10px] text-muted-foreground">
							{issue.error_code}
						</span>
					{/if}
				</div>
				<div class="mt-1 flex flex-wrap items-center gap-x-2 gap-y-0.5 text-[11px] text-muted-foreground">
					<span>Desk <span class="font-medium text-foreground/80">{issueStore.deskDisplay(issue)}</span></span>
					<span>·</span>
					<span>Reported by <span class="font-medium text-foreground/80">{issueStore.reporterDisplay(issue)}</span></span>
					<span>·</span>
					<span>{createdAgo}</span>
					{#if resolvedAgo}
						<span>·</span>
						<span class="text-emerald-600 dark:text-emerald-400">Resolved {resolvedAgo}</span>
					{/if}
				</div>
			</div>
		</button>

		{#if !isResolved}
			<Button
				size="sm"
				variant="outline"
				class="shrink-0"
				onclick={resolve}
				disabled={resolving || !canAttempt}
				title={!canAttempt ? 'Only the reporter or an admin can resolve' : undefined}
			>
				{resolving ? 'Resolving…' : 'Resolve'}
			</Button>
		{/if}
	</div>

	{#if expanded}
		<div class="border-t border-border p-3 text-xs">
			{#if issue.description}
				<p class="whitespace-pre-wrap">{issue.description}</p>
			{:else}
				<p class="italic text-muted-foreground">No description provided.</p>
			{/if}
			{#if error}
				<p class="mt-2 text-destructive">{error}</p>
			{/if}
		</div>
	{/if}
</div>