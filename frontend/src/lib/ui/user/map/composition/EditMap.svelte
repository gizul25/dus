<script lang="ts">
	import { onMount } from 'svelte';
	import MapViewport from '../rendering/MapViewport.svelte';
	import MapStage from '../rendering/MapStage.svelte';
	import FloorSwitcher from '../chrome/FloorSwitcher.svelte';
	import FilterSelector from '../chrome/FilterSelector.svelte';
	import EditToolbar from '../chrome/EditToolbar.svelte';
	import FloorPopup from '../chrome/FloorPopup.svelte';
	import SearchBar from '../chrome/SearchBar.svelte';
	import SaveIndicator from '../chrome/SaveIndicator.svelte';
	import { mapStore } from '../store/map.svelte';
	import { viewStore } from '../store/view.svelte';
	import { computeContentBounds } from '../contentBounds';
	import { useColorHistory } from '../store/colorHistory.svelte';

	const colors = useColorHistory();
	const focusBounds = $derived(computeContentBounds(mapStore.currentFloor));

	function onKey(e: KeyboardEvent) {
		const t = e.target as HTMLElement;
		if (t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.isContentEditable)) {
			return;
		}

		const mod = e.ctrlKey || e.metaKey;
		if (mod && e.key.toLowerCase() === 'z' && !e.shiftKey) {
			e.preventDefault();
			mapStore.undo();
		} else if (mod && (e.key.toLowerCase() === 'y' || (e.key.toLowerCase() === 'z' && e.shiftKey))) {
			e.preventDefault();
			mapStore.redo();
		} else if (e.key === 'Escape') {
			if (viewStore.floorPopupOpen) {
				viewStore.closeFloorPopup();
			} else {
				viewStore.clear();
			}
		} else if (e.key === 'Delete' || e.key === 'Backspace') {
			if (viewStore.selectedDeskId) {
				e.preventDefault();
				mapStore.removeDesk(viewStore.selectedDeskId);
			} else if (viewStore.selectedRoomId) {
				e.preventDefault();
				mapStore.removeRoom(viewStore.selectedRoomId);
			}
		}
	}

	function onVisibility() {
		if (document.visibilityState === 'hidden' && mapStore.dirty) {
			mapStore.flushSave();
		}
	}

	onMount(() => {
		mapStore.load();
		window.addEventListener('keydown', onKey);
		document.addEventListener('visibilitychange', onVisibility);
		return () => {
			window.removeEventListener('keydown', onKey);
			document.removeEventListener('visibilitychange', onVisibility);
		};
	});
</script>

<div class="flex h-full flex-col gap-3">
	<div class="flex flex-wrap items-start justify-between gap-3">
		<div class="flex flex-col gap-2">
			<div class="flex flex-wrap items-start gap-2">
				<FilterSelector />
				<SearchBar />
			</div>
			<EditToolbar />
		</div>
		<div class="flex flex-col items-end gap-2">
			<FloorSwitcher />
			<SaveIndicator />
		</div>
	</div>

	<div class="relative flex-1 overflow-hidden rounded-lg border border-border bg-card">
		{#if mapStore.loading && mapStore.floors.length === 0}
			<div class="flex h-full items-center justify-center text-sm text-muted-foreground">
				Loading map…
			</div>
		{:else if mapStore.error && mapStore.floors.length === 0}
			<div class="flex h-full items-center justify-center text-sm text-destructive">
				{mapStore.error}
			</div>
		{:else if mapStore.currentFloor}
			<MapViewport
				defaultScale={0.8}
				{focusBounds}
				showGrid
				onCenterChange={(px, py) => mapStore.setViewportCenter(px, py)}
			>
				{#key mapStore.currentFloorId}
					<MapStage
						floor={mapStore.currentFloor}
						filter={viewStore.filter}
						mode="edit"
						tool={viewStore.tool}
						selectedDeskId={viewStore.selectedDeskId}
						selectedRoomId={viewStore.selectedRoomId}
						cellPopup={viewStore.cellPopup}
						recentColors={colors.recent}
						onDeskClick={(id) => viewStore.selectDesk(id)}
						onDeskUpdate={(id, patch) => mapStore.updateDesk(id, patch)}
						onDeskRemove={(id) => mapStore.removeDesk(id)}
						onRoomPaint={(cells) => mapStore.paintCells(cells)}
						onRoomErase={(cells) => mapStore.eraseCells(cells)}
						onRoomSelect={(id) => viewStore.selectRoom(id)}
						onRoomRename={(id, name) => mapStore.renameRoom(id, name)}
						onRoomColorChange={(id, c) => {
							mapStore.setRoomColor(id, c);
							colors.push(c);
						}}
						onRoomRemove={(id) => mapStore.removeRoom(id)}
						onEmptyCellClick={(gx, gy) => viewStore.openCellPopup(gx, gy)}
						onAddDeskAt={(gx, gy) => mapStore.addDeskAt(gx, gy)}
						onAddRoomAt={(gx, gy) => mapStore.addRoomAt(gx, gy)}
						onCloseCellPopup={() => viewStore.closeCellPopup()}
						onEmptyClick={() => viewStore.clear()}
					/>
				{/key}
			</MapViewport>
		{/if}
	</div>
</div>

{#if viewStore.floorPopupOpen && mapStore.currentFloor}
	<div
		class="fixed inset-0 z-40 flex items-center justify-center bg-background/60 backdrop-blur-sm"
		role="presentation"
		onclick={() => viewStore.closeFloorPopup()}
	>
		<div data-interactive role="presentation" onclick={(e) => e.stopPropagation()}>
			<FloorPopup
				floor={mapStore.currentFloor}
				canDelete={mapStore.floors.length > 1}
				onRename={(name) => mapStore.renameFloor(mapStore.currentFloorId, name)}
				onReset={() => {
					mapStore.resetFloor(mapStore.currentFloorId);
					viewStore.closeFloorPopup();
				}}
				onDelete={() => {
					mapStore.removeFloor(mapStore.currentFloorId);
					viewStore.closeFloorPopup();
				}}
				onClose={() => viewStore.closeFloorPopup()}
			/>
		</div>
	</div>
{/if}