<script lang="ts">
	import { mapStore } from '../store/map.svelte';
</script>

<div class="flex items-center gap-1.5 text-xs">
	{#if mapStore.saving}
		<span class="h-1.5 w-1.5 animate-pulse rounded-full bg-primary"></span>
		<span class="text-muted-foreground">Saving…</span>
	{:else if mapStore.saveError}
		<span class="h-1.5 w-1.5 rounded-full bg-destructive"></span>
		<button
			type="button"
			class="text-destructive hover:underline"
			title={mapStore.saveError}
			onclick={() => mapStore.flushSave()}
		>
			Save failed · Retry
		</button>
	{:else if mapStore.dirty}
		<span class="h-1.5 w-1.5 rounded-full bg-muted-foreground"></span>
		<span class="text-muted-foreground">Unsaved</span>
	{:else if mapStore.loading}
		<span class="text-muted-foreground">Loading…</span>
	{:else if mapStore.error}
		<span class="h-1.5 w-1.5 rounded-full bg-destructive"></span>
		<button
			type="button"
			class="text-destructive hover:underline"
			title={mapStore.error}
			onclick={() => mapStore.load()}
		>
			Load failed · Retry
		</button>
	{:else}
		<span class="h-1.5 w-1.5 rounded-full bg-emerald-500"></span>
		<span class="text-muted-foreground">Saved</span>
	{/if}
</div>