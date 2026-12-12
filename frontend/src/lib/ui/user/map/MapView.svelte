<script lang="ts">
	import MapViewport from './MapViewport.svelte';
	import MapStage from './MapStage.svelte';
	import FloorSwitcher from './FloorSwitcher.svelte';
	import FilterSelector from './FilterSelector.svelte';
	import { mapStore } from './store.svelte';
</script>

<div class="flex h-full flex-col gap-3">
	<div class="flex flex-wrap items-start justify-between gap-3">
		<FilterSelector />
		<FloorSwitcher />
	</div>
	<div class="relative flex-1 overflow-hidden rounded-lg border border-border bg-card">
		{#if mapStore.currentFloor}
			<MapViewport minScale={0.25} maxScale={4} defaultScale="fit">
				<MapStage
					floor={mapStore.currentFloor}
					filter={mapStore.filter}
					mode="view"
					tool="pan"
					selectedDeskId={mapStore.selectedDeskId}
					selectedRoomId={null}
					onDeskClick={(id) => mapStore.selectDesk(id)}
					onDeskUpdate={() => {}}
					onDeskRemove={() => {}}
					onRoomPaint={() => {}}
					onRoomErase={() => {}}
					onRoomSelect={() => {}}
					onRoomRename={() => {}}
					onRoomRemove={() => {}}
					onEmptyClick={() => mapStore.clearSelection()}
				/>
			</MapViewport>
		{/if}
	</div>
</div>