<script lang="ts">
	import * as Card from '#lib/components/ui/card/index.js';
	import DeskHeight from './DeskHeight.svelte';
	import Profiles from './Profiles.svelte';
	import Separator from '#lib/components/ui/separator/separator.svelte';
	import { setDesiredDeskHeight } from '#lib/api/admin/desks.ts';

	// TODO: fetch DB for these. Need desk session tho
	const deskId = '3f457c7f-5d52-4767-89a9-459ed8a8ef5f';
	const initialHeight = 75;
	const minHeight = 60;
	const maxHeight = 135;
	let { isCheckedIn } = $props();
	let currentHeight = $state(initialHeight);
	let targetHeight = $state(initialHeight);

	async function onSetHeight(targetHeight: number) {
		console.log('onSetHeight', targetHeight);
		const targetHeightMm = targetHeight * 10;
		await setDesiredDeskHeight(deskId, targetHeightMm);
	}
</script>

<Card.Root class="h-full gap-2 py-2">
	<Card.Header class="border-b [.border-b]:pb-2">
		<Card.Title class="text-base font-medium">Desk Height</Card.Title>
	</Card.Header>
	<Card.Content class="flex flex-col gap-4 py-2">
		<DeskHeight
			{currentHeight}
			{minHeight}
			{maxHeight}
			{isCheckedIn}
			bind:targetHeight
			{onSetHeight}
		/>
		<Separator />
		<Profiles bind:targetHeight {isCheckedIn} />
	</Card.Content>
	<Card.Footer></Card.Footer>
</Card.Root>
