<script lang="ts">
	import { viewStore } from '../store/view.svelte';
</script>

<div class="relative">
	<input
		type="text"
		placeholder="Search for desks or users…"
		value={viewStore.searchQuery}
		oninput={(e) => viewStore.setSearchQuery(e.currentTarget.value)}
		class="h-8 w-56 rounded border border-border bg-background pl-7 pr-7 text-xs"
	/>
	<span class="pointer-events-none absolute left-2 top-1/2 -translate-y-1/2 text-xs text-muted-foreground">⌕</span>
	{#if viewStore.searchQuery}
		<button
			type="button"
			class="absolute right-1 top-1/2 -translate-y-1/2 rounded p-0.5 text-muted-foreground hover:bg-muted"
			onclick={() => viewStore.setSearchQuery('')}
			aria-label="Clear search"
		>✕</button>
	{/if}
</div>