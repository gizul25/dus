<script lang="ts">
	import MapViewport from './MapViewport.svelte';
	import MapStage from './MapStage.svelte';
	import FloorSwitcher from './FloorSwitcher.svelte';
	import FilterSelector from './FilterSelector.svelte';
	import EditToolbar from './EditToolbar.svelte';
	import { mapStore } from './store.svelte';
</script>

<div class="flex h-full flex-col gap-3">
	<div class="flex flex-wrap items-start justify-between gap-3">
		<div class="flex flex-col gap-2">
			<FilterSelector />
			<EditToolbar />
		</div>
		<FloorSwitcher />
	</div>
	<div class="relative flex-1 overflow-hidden rounded-lg border border-border bg-card">
		{#if mapStore.currentFloor}
			<MapViewport minScale={0.25} maxScale={4} defaultScale="fit">
				<MapStage
					floor={mapStore.currentFloor}
					filter={mapStore.filter}
					mode="edit"
					tool={mapStore.tool}
					selectedDeskId={mapStore.selectedDeskId}
					selectedRoomId={mapStore.selectedRoomId}
					onDeskClick={(id) => mapStore.selectDesk(id)}
					onDeskUpdate={(id, patch) => mapStore.updateDesk(id, patch)}
					onDeskRemove={(id) => mapStore.removeDesk(id)}
					onRoomPaint={(cells) => mapStore.paintCells(cells)}
					onRoomErase={(cells) => mapStore.eraseCells(cells)}
					onRoomSelect={(id) => mapStore.selectRoom(id)}
					onRoomRename={(id, name) => mapStore.renameRoom(id, name)}
					onRoomRemove={(id) => mapStore.removeRoom(id)}
					onEmptyClick={() => mapStore.clearSelection()}
				/>
			</MapViewport>
		{/if}
	</div>
</div>