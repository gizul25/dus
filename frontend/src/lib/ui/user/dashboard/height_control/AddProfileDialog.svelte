<script lang="ts">
	import * as Dialog from '#lib/components/ui/dialog/index.js';
	import * as Field from '#lib/components/ui/field/index.js';
	import { Button, buttonVariants } from '#lib/components/ui/button/index.js';
	import { Input } from '#lib/components/ui/input/index.js';
	import { Label } from '#lib/components/ui/label/index.js';
	import type { DeskProfileChange } from '#lib/api/desk_profile.ts';

	let { open = $bindable(), requestAddProfile } = $props();

	let editingProfile: DeskProfileChange | null = $state(null);

	$effect(async () => {
		if (open) {
			editingProfile = {
				name: '',
				deskHeightMm: 0
			};
		}
	});

	async function onSubmit() {
		await requestAddProfile(editingProfile!);
		open = false;
	}
</script>

<Dialog.Root bind:open>
	<form>
		<Dialog.Content class="sm:max-w-sm">
			<Dialog.Header>
				<Dialog.Title>Add profile</Dialog.Title>
			</Dialog.Header>
			<Field.Group>
				{#if editingProfile !== null}
					<Field.Field>
						<Label for="profile-name">Profile name</Label>
						<Input id="profile-name" type="string" bind:value={editingProfile!.name} />
					</Field.Field>
					<Field.Field>
						<Label for="profile-height">Profile height (in mm)</Label>
						<Input id="profile-height" type="number" bind:value={editingProfile!.deskHeightMm} />
					</Field.Field>
				{:else}
					<p>Loading...</p>
				{/if}
			</Field.Group>
			<Dialog.Footer>
				<Dialog.Close type="button" class={buttonVariants({ variant: 'outline' })}>
					Cancel
				</Dialog.Close>
				<Button type="submit" onclick={onSubmit}>Save</Button>
			</Dialog.Footer>
		</Dialog.Content>
	</form>
</Dialog.Root>
