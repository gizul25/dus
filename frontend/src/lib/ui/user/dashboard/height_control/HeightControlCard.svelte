<script lang="ts">
	import * as Card from '#lib/components/ui/card/index.js';
	import DeskHeight from './DeskHeight.svelte';
	import Profiles from './Profiles.svelte';
	import Separator from '#lib/components/ui/separator/separator.svelte';
	import { setDesiredDeskHeight } from '#lib/api/desks.ts';

	let { isCheckedIn, desk, currentHeight } = $props();
	// A bit strange to only pass on init but sure
	let targetHeight = $state(currentHeight);

	const minHeightCm = $derived((desk?.min_height_mm ?? 0) / 10);
	const maxHeightCm = $derived((desk?.max_height_mm ?? 0) / 10);

	async function onSetHeight(targetHeight: number) {
		console.log('onSetHeight', targetHeight);
		const targetHeightMm = targetHeight * 10;
		await setDesiredDeskHeight(desk.id, targetHeightMm);
	}
</script>

<Card.Root class="h-full gap-2 py-2">
	<Card.Header class="border-b [.border-b]:pb-2">
		<Card.Title class="text-base font-medium">Desk Height</Card.Title>
	</Card.Header>
	<Card.Content class="flex flex-col gap-4 py-2">
		<DeskHeight
			{currentHeight}
			minHeight={minHeightCm}
			maxHeight={maxHeightCm}
			{isCheckedIn}
			bind:targetHeight
			{onSetHeight}
		/>
		<Separator />
		<Profiles bind:targetHeight {isCheckedIn} />
	</Card.Content>
	<Card.Footer></Card.Footer>
</Card.Root>
