<script lang="ts">
	import * as Card from '#lib/components/ui/card/index.js';
	import Button from '#lib/components/ui/button/button.svelte';
	import { RiSettings4Line } from 'remixicon-svelte';
	import Timer from './Timer.svelte';
	import SettingsDialog from './SettingsDialog.svelte';
	import {
		cancelHealthReminder,
		createUserHealthReminder,
		extendHealthReminder,
		getActiveUserHealthReminder,
		pauseHealthReminder,
		type HealthReminder
	} from '#lib/api/health_reminder.ts';

	let { isCheckedIn } = $props();
	let settingsDialogOpen = $state(false);

	let reminder: HealthReminder | null = $state(null);

	$effect(async () => {
		if (isCheckedIn) {
			reminder = await getActiveUserHealthReminder();
			console.log('reminder', reminder);
		}
	});

	async function extendTimer(durationS: number) {
		reminder = await extendHealthReminder(reminder!.id, durationS);
	}

	async function requestPause(isUserPaused: boolean) {
		reminder = await pauseHealthReminder(reminder!.id, isUserPaused);
	}

	async function resetTimer() {
		await cancelHealthReminder(reminder!.id);
		reminder = null;
	}

	async function requestStart() {
		reminder = await createUserHealthReminder();
	}
</script>

<Card.Root class="h-full gap-2 py-2">
	<Card.Header class="border-b [.border-b]:pb-2">
		<div class="flex items-center justify-between">
			<Card.Title class="text-base font-medium">Health Timer</Card.Title>
			<Button
				onclick={() => (settingsDialogOpen = true)}
				variant="ghost"
				size="icon-sm"
				class="size-6 p-0"
			>
				<RiSettings4Line />
			</Button>
		</div>
	</Card.Header>
	<Card.Content class="flex flex-1 justify-center">
		<Timer {reminder} {requestPause} />
	</Card.Content>
	<Card.Footer class="justify-center p-2">
		{#if isCheckedIn && reminder != null}
			<div class="flex gap-2">
				<Button variant="outline" onclick={() => extendTimer(5 * 60)}>+ 5 min</Button>
				<Button variant="outline" onclick={() => resetTimer()}>Reset</Button>
			</div>
		{:else if isCheckedIn}
			<div class="flex gap-2">
				<p class="p-2">Health reminder timer is inactive.</p>
				<Button variant="outline" onclick={() => requestStart()}>Start</Button>
			</div>
		{:else}
			<p class="p-2">Check in to start your timer.</p>
		{/if}
	</Card.Footer>
</Card.Root>

<SettingsDialog bind:open={settingsDialogOpen} />
