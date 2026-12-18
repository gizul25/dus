<script lang="ts">
	import { onMount } from 'svelte';
	import MapViewport from '../rendering/MapViewport.svelte';
	import MapStage from '../rendering/MapStage.svelte';
	import FloorStepper from '../chrome/FloorStepper.svelte';
	import { mapStore } from '../store/map.svelte';
	import { computeContentBounds } from '../contentBounds';
	import { POLL_MS } from '../constants';

	const focusBounds = $derived(computeContentBounds(mapStore.currentFloor));

	onMount(() => {
		mapStore.load();
		const interval = setInterval(() => {
			if (document.visibilityState === 'visible') {
				mapStore.load();
			}
		}, POLL_MS);
		return () => clearInterval(interval);
	});
</script>

<div class="relative h-full min-h-40 w-full overflow-hidden rounded-md border border-border bg-card">
	{#if mapStore.loading && mapStore.floors.length === 0}
		<div class="flex h-full items-center justify-center text-xs text-muted-foreground">
			Loading…
		</div>
	{:else if mapStore.error && mapStore.floors.length === 0}
		<div class="flex h-full items-center justify-center text-xs text-destructive">
			Map unavailable
		</div>
	{:else if mapStore.currentFloor}
		<MapViewport defaultScale="fit" {focusBounds} showGrid={false} autoFit>
			{#key mapStore.currentFloorId}
				<MapStage
					floor={mapStore.currentFloor}
					filter="occupation"
					mode="mini"
					tool="pan"
					selectedDeskId={null}
					selectedRoomId={null}
					cellPopup={null}
					recentColors={[]}
					onDeskClick={() => {}}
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
					onEmptyClick={() => {}}
				/>
			{/key}
		</MapViewport>
		<FloorStepper />
	{/if}
</div>