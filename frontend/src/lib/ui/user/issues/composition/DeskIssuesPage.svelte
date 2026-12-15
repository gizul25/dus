<script lang="ts">
	import { onMount } from 'svelte';
	import { Button } from '#lib/components/ui/button';
	import { issueStore } from '../store.svelte';
	import IssueCreateForm from '../chrome/IssueCreateForm.svelte';
	import IssueFilterBar from '../chrome/IssueFilterBar.svelte';
	import IssueList from '../chrome/IssueList.svelte';

	onMount(() => {
		if (issueStore.issues.length === 0) {
			issueStore.load();
		}
	});
</script>

<svelte:head><title>Desk issues</title></svelte:head>

<div class="min-h-screen bg-rgba(255, 255, 255, 0) p-4 text-foreground md:p-6">
	<div class="mx-auto max-w-5xl space-y-4">
		<header class="flex flex-wrap items-end justify-between gap-2">
			<div>
				<h1 class="text-xl font-semibold">Desk issues</h1>
				<p class="text-xs text-muted-foreground">
					Report new issues · filter and resolve existing ones
				</p>
			</div>
			<div class="flex items-center gap-3 text-xs text-muted-foreground">
				<span class="tabular-nums">
					<span class="font-semibold text-foreground">{issueStore.openCount}</span> open
				</span>
				<span class="tabular-nums">
					<span class="font-semibold text-foreground">{issueStore.resolvedCount}</span> resolved
				</span>
				<Button size="sm" variant="ghost" onclick={() => issueStore.load()}>Refresh</Button>
			</div>
		</header>

		<IssueCreateForm />

		<section class="space-y-3">
			<div class="flex flex-wrap items-baseline justify-between gap-2">
				<h2 class="text-sm font-semibold">Issue history</h2>
				<span class="text-xs tabular-nums text-muted-foreground">
					{issueStore.filtered.length} of {issueStore.issues.length}
				</span>
			</div>
			<IssueFilterBar />
			<IssueList />
		</section>
	</div>
</div>