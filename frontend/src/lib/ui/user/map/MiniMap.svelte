<script lang="ts">
	import MapViewport from './MapViewport.svelte';
	import MapStage from './MapStage.svelte';
	import FloorStepper from './FloorStepper.svelte';
	import { mapStore } from './store.svelte';
</script>

<div class="relative h-full w-full overflow-hidden rounded-md border border-border bg-card">
	{#if mapStore.currentFloor}
		<MapViewport minScale={0.5} maxScale={4} defaultScale="fit">
			<MapStage
				floor={mapStore.currentFloor}
				filter="occupation"
				mode="mini"
				tool="pan"
				selectedDeskId={null}
				selectedRoomId={null}
				onDeskClick={() => {}}
				onDeskUpdate={() => {}}
				onDeskRemove={() => {}}
				onRoomPaint={() => {}}
				onRoomErase={() => {}}
				onRoomSelect={() => {}}
				onRoomRename={() => {}}
				onRoomRemove={() => {}}
				onEmptyClick={() => {}}
			/>
		</MapViewport>
		<FloorStepper />
	{/if}
</div>