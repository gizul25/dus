<script lang="ts">
	import MapViewport from '../rendering/MapViewport.svelte';
	import MapStage from '../rendering/MapStage.svelte';
	import FloorStepper from '../chrome/FloorStepper.svelte';
	import { mapStore } from '../store/map.svelte';
	import { computeContentBounds } from '../contentBounds';

	const focusBounds = $derived(computeContentBounds(mapStore.currentFloor));
</script>

<div class="relative h-full min-h-40 w-full overflow-hidden rounded-md border border-border bg-card">
	{#if mapStore.currentFloor}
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