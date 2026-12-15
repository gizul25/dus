<script lang="ts">
	import { checkIn, updateStatus } from '#lib/api/desk_sessions.ts';
	import Button from '#lib/components/ui/button/button.svelte';
	import * as Card from '#lib/components/ui/card/index.js';
	import Separator from '#lib/components/ui/separator/separator.svelte';
	import AvailabilitySelect from './AvailabilitySelect.svelte';
	import CheckInDialog from './CheckInDialog.svelte';

	let { isCheckedIn, deskSession, desk, requestCheckOut, onNewDeskSession } = $props();
	let checkInDialogOpen = $state(false);

	let sessionTimeStr = $state(null);

	function updateSessionTimeStr() {
		if (deskSession == null) {
			sessionTimeStr = null;
			return;
		}
		const startDate = new Date(deskSession.started_at + 'Z');
		const dateNow = new Date();
		const diffDateMs = dateNow - startDate;
		const newSessionTime = {
			seconds: Math.floor(diffDateMs / 1000) % 60,
			minutes: Math.floor(diffDateMs / 1000 / 60) % 60,
			hours: Math.floor(diffDateMs / 1000 / 60 / 60)
		};
		newSessionTime.seconds = newSessionTime.seconds.toString().padStart(2, '0');
		newSessionTime.minutes = newSessionTime.minutes.toString().padStart(2, '0');
		newSessionTime.hours = newSessionTime.hours > 0 ? newSessionTime.hours.toString() : null;
		const newSessionTimeStr =
			newSessionTime.hours > 0
				? `${newSessionTime.hours}:${newSessionTime.minutes}:${newSessionTime.seconds}`
				: `${newSessionTime.minutes}:${newSessionTime.seconds}`;
		sessionTimeStr = newSessionTimeStr;
	}

	async function setDeskStatus(newDeskStatus) {
		const newDeskSession = await updateStatus(deskSession.id, newDeskStatus);
		onNewDeskSession(newDeskSession);
	}

	async function requestCheckIn(deskId: string) {
		const newDeskSession = await checkIn(deskId);
		onNewDeskSession(newDeskSession);
	}

	$effect(() => {
		const intervalId = setInterval(updateSessionTimeStr, 200);

		return () => clearInterval(intervalId);
	});
</script>

<Card.Root class="h-full gap-2 py-2">
	<Card.Header class="border-b [.border-b]:pb-2">
		<Card.Title class="text-base font-medium">My Session</Card.Title>
	</Card.Header>
	<Card.Content class="flex flex-1 flex-col justify-center gap-4 py-2">
		{#if isCheckedIn}
			<div class="flex flex-col items-center gap-1">
				<p class="text-sm text-muted-foreground">Checked in at</p>
				<p class="text-2xl font-semibold">{desk?.name}</p>
			</div>
			<Separator />
			<div class="flex items-center justify-between gap-2">
				<p class="text-sm text-muted-foreground">Session time</p>
				<p class="tabular-num text-xl font-semibold">{sessionTimeStr ?? '-'}</p>
			</div>
			<div class="flex items-center justify-between gap-2">
				<p class="text-sm text-muted-foreground">Availability</p>
				<AvailabilitySelect
					bind:value={
						() => {
							console.log('reading', deskSession.status);
							return deskSession.status;
						},
						(newDeskStatus) => setDeskStatus(newDeskStatus)
					}
				/>
			</div>
		{:else}
			<div class="flex flex-col items-center gap-2">
				<p class="text-2xl font-semibold">No active session</p>
				<p>Check in to a desk to start your session.</p>
			</div>
		{/if}
	</Card.Content>
	<Card.Footer class="justify-center p-2">
		{#if isCheckedIn}
			<Button onclick={requestCheckOut} variant="outline" class="">Check out</Button>
		{:else}
			<Button onclick={() => (checkInDialogOpen = true)} class="">Check in</Button>
		{/if}
	</Card.Footer>
</Card.Root>
<CheckInDialog bind:isCheckedIn bind:open={checkInDialogOpen} {deskSession} {requestCheckIn} />
