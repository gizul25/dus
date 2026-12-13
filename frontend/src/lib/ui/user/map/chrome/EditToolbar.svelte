<script lang="ts">
	import { Button } from '#lib/components/ui/button';
	import { mapStore } from '../store/map.svelte';
	import { viewStore } from '../store/view.svelte';
	import type { EditTool } from '../types';

	const tools: { key: EditTool; label: string }[] = [
		{ key: 'pan', label: 'Pan' },
		{ key: 'select', label: 'Select' }
	];
</script>

<div class="flex flex-wrap items-center gap-1">
	{#each tools as t (t.key)}
		<Button
			size="sm"
			variant={viewStore.tool === t.key ? 'default' : 'outline'}
			onclick={() => viewStore.setTool(t.key)}
		>{t.label}</Button>
	{/each}
	<div class="h-5 w-px bg-border"></div>
	<Button size="sm" variant="outline" onclick={() => mapStore.addDesk()}>+ Desk</Button>
	<Button size="sm" variant="outline" onclick={() => mapStore.addFloor()}>+ Floor</Button>
	<Button size="sm" variant="ghost" onclick={() => viewStore.openFloorPopup()}>
		Edit floor
	</Button>
	<div class="h-5 w-px bg-border"></div>
	<Button
		size="sm"
		variant="ghost"
		onclick={() => mapStore.undo()}
		disabled={!mapStore.canUndo}
		title="Undo (Ctrl+Z)"
	>↶</Button>
	<Button
		size="sm"
		variant="ghost"
		onclick={() => mapStore.redo()}
		disabled={!mapStore.canRedo}
		title="Redo (Ctrl+Y)"
	>↷</Button>
</div>