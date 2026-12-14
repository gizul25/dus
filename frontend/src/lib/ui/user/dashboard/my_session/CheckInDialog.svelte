<script lang="ts">
	import * as Dialog from '#lib/components/ui/dialog/index.js';
	import * as Field from '#lib/components/ui/field/index.js';
	import { Button, buttonVariants } from '#lib/components/ui/button/index.js';
	import { checkIn, getDeskStatuses, type DeskStatus } from '#lib/api/desk_sessions.ts';

	let { open = $bindable(), isCheckedIn = $bindable(), deskSession, requestCheckIn } = $props();

	let deskStatuses: DeskStatus[] = $state([]);


	$effect(async () => {
		if (open) {
			deskStatuses = await getDeskStatuses();
		}
	})

	async function onCheckIn(deskId: string) {
		await requestCheckIn(deskId);
		open = false;
	}
</script>

<Dialog.Root bind:open>
	<form>
		<Dialog.Content class="sm:max-w-sm">
			<Dialog.Header>
				<Dialog.Title>Available desks</Dialog.Title>
			</Dialog.Header>
			<Field.Group>
				<ul>
					{#each deskStatuses as deskStatus (deskStatus.desk_id)}
						<li class="flex items-center justify-between gap-4 border-b py-3">
							<p>{deskStatus.name}</p>
							{#if deskStatus.desk_id === deskSession?.desk_id}
								<p>Your desk</p>
							{:else if deskStatus.occupied}
								<p>Occupied</p>
							{:else}
								<Button type="submit" onclick={() => onCheckIn(deskStatus.desk_id)}>Check in</Button
								>
							{/if}
						</li>
					{/each}
				</ul>
			</Field.Group>
			<Dialog.Footer>
				<Dialog.Close type="button" class={buttonVariants({ variant: 'outline' })}>
					Cancel
				</Dialog.Close>
			</Dialog.Footer>
		</Dialog.Content>
	</form>
</Dialog.Root>
