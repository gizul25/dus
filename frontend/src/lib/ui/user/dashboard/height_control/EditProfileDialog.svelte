<script lang="ts">
	import * as Dialog from '#lib/components/ui/dialog/index.js';
	import * as Field from '#lib/components/ui/field/index.js';
	import { Button, buttonVariants } from '#lib/components/ui/button/index.js';
	import { Input } from '#lib/components/ui/input/index.js';
	import { Label } from '#lib/components/ui/label/index.js';
	import type { DeskProfileChange } from '#lib/api/desk_profile.ts';

	let { profile, open = $bindable(), requestUpdateProfile } = $props();

	let editingProfile: DeskProfileChange | null = $state(null);
	let isDefault = $state(false);

	$effect(() => {
		if (open) {
			editingProfile = {
				name: profile.name,
				deskHeightMm: profile.deskHeightMm
			};
			isDefault = profile.isDefault;
		}
	});

	async function onSubmit() {
		console.log('profile', profile)
		await requestUpdateProfile(profile.id, editingProfile!);
		open = false;
	}
</script>

<Dialog.Root bind:open>
	<form>
		<Dialog.Content class="sm:max-w-sm">
			<Dialog.Header>
				<Dialog.Title>Edit profile</Dialog.Title>
			</Dialog.Header>
			<Field.Group>
				{#if editingProfile !== null}
					<Field.Field>
						<Label for="profile-name">Profile name</Label>
						<Input
							id="profile-name"
							type="string"
							disabled={isDefault}
							bind:value={editingProfile!.name}
						/>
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
