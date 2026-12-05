<script lang="ts">
	import * as Card from '#lib/components/ui/card/index.js';
	import Button from '#lib/components/ui/button/button.svelte';
	import { RiSettings4Line } from 'remixicon-svelte';
	import Timer from './Timer.svelte';
	import SettingsDialog from './SettingsDialog.svelte';

	let { isCheckedIn } = $props();
	let settingsDialogOpen = $state(false);

	// time in seconds
	let totalDuration = $state(30 * 60);
	let timeRemaining = $state(23 * 60);
	let isPaused = $state(true);
</script>

<Card.Root class="h-full gap-2 py-2">
	<Card.Header class="border-b [.border-b]:pb-2">
		<div class="flex items-center justify-between">
			<Card.Title class="text-base font-medium">Health Timer</Card.Title>
			<Button
				onclick={() => (settingsDialogOpen = true)}
				variant="ghost"
				size="icon-sm"
				class="size-6 p-0">
				<RiSettings4Line />
			</Button>
		</div>
	</Card.Header>
	<Card.Content class="flex flex-1 justify-center">
		<Timer {isCheckedIn} {totalDuration} {timeRemaining} {isPaused} />
	</Card.Content>
	<Card.Footer class="justify-center p-2">
		{#if isCheckedIn}
			<Button variant="outline" onclick={() => {timeRemaining += 5 * 60, totalDuration += 5 * 60}}>
			+ 5 min
			</Button>
		{:else}
			<p class="p-2">Check in to start your timer.</p>
		{/if}
	</Card.Footer>
</Card.Root>

<SettingsDialog bind:open={settingsDialogOpen} />
