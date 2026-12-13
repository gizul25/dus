<script lang="ts">
	import * as Card from '#lib/components/ui/card';
	import MapViewport from '../rendering/MapViewport.svelte';
	import MapStage from '../rendering/MapStage.svelte';
	import { mapStore } from '../store/map.svelte';
	import { computeContentBounds } from '../contentBounds';

	interface Props {
		columns?: 1 | 2 | 3 | 4;
	}

	let { columns = 2 }: Props = $props();

	const gridClass = $derived(
		columns === 1
			? 'grid-cols-1'
			: columns === 2
				? 'grid-cols-1 md:grid-cols-2'
				: columns === 3
					? 'grid-cols-1 md:grid-cols-2 lg:grid-cols-3'
					: 'grid-cols-1 md:grid-cols-2 lg:grid-cols-4'
	);
</script>

<Card.Root>
	<Card.Header>
		<div class="flex items-baseline justify-between gap-3">
			<Card.Title class="text-sm">Office overview</Card.Title>
			<span class="text-xs text-muted-foreground">{mapStore.visibleFloors.length} floors</span>
		</div>
	</Card.Header>
	<Card.Content>
		<div class="grid {gridClass} gap-4">
			{#each mapStore.visibleFloors as floor (floor.id)}
				{@const occupied = floor.desks.filter((d) => d.occupied).length}
				{@const bounds = computeContentBounds(floor)}
				<div class="flex flex-col gap-1.5">
					<div class="flex items-baseline justify-between text-xs">
						<span class="font-medium">{floor.name}</span>
						<span class="tabular-nums text-muted-foreground">{occupied} / {floor.desks.length} occupied</span>
					</div>
					<div class="h-40 w-full overflow-hidden rounded-md border border-border bg-card">
						<MapViewport defaultScale="fit" focusBounds={bounds} showGrid={false}>
							{#key `${floor.id}-mini`}
								<MapStage
									{floor}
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
					</div>
				</div>
			{/each}
		</div>
	</Card.Content>
</Card.Root>