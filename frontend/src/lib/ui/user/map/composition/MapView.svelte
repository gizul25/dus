<script lang="ts">
	import { onMount } from 'svelte';
	import MapViewport from '../rendering/MapViewport.svelte';
	import MapStage from '../rendering/MapStage.svelte';
	import FloorSwitcher from '../chrome/FloorSwitcher.svelte';
	import FilterSelector from '../chrome/FilterSelector.svelte';
	import { mapStore } from '../store/map.svelte';
	import { viewStore } from '../store/view.svelte';
	import { computeContentBounds } from '../contentBounds';

	const focusBounds = $derived(computeContentBounds(mapStore.currentFloor));

	function onKey(e: KeyboardEvent) {
		if (e.key === 'Escape') {
			viewStore.clear();
		}
	}

	onMount(() => {
		window.addEventListener('keydown', onKey);
		return () => window.removeEventListener('keydown', onKey);
	});
</script>

<div class="flex h-full flex-col gap-3">
	<div class="flex flex-wrap items-start justify-between gap-3">
		<FilterSelector />
		<FloorSwitcher />
	</div>

	<div class="relative flex-1 overflow-hidden rounded-lg border border-border bg-card">
		{#if mapStore.currentFloor}
			<MapViewport defaultScale="fit" {focusBounds} showGrid={false}>
				{#key mapStore.currentFloorId}
					<MapStage
						floor={mapStore.currentFloor}
						filter={viewStore.filter}
						mode="view"
						tool="pan"
						selectedDeskId={viewStore.selectedDeskId}
						selectedRoomId={null}
						cellPopup={null}
						recentColors={[]}
						onDeskClick={(id) => viewStore.selectDesk(id)}
						onDeskUpdate={() => {}}
						onDeskRemove={() => {}}
						onRoomPaint={() => {}}
						onRoomErase={() => {}}
						onRoomSelect={() => {}}
						onRoomRename={() => {}}
						onRoomColorChange={() => {}}
						onRoomRemove={() => {}}
						onEmptyCellClick={() => {}}
						onAddDeskAt={() => {}}
						onAddRoomAt={() => {}}
						onCloseCellPopup={() => {}}
						onEmptyClick={() => viewStore.clear()}
					/>
				{/key}
			</MapViewport>
		{/if}
	</div>
</div>