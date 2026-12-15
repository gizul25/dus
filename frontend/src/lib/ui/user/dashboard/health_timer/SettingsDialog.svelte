<script lang="ts">
	import * as Dialog from '#lib/components/ui/dialog/index.js';
	import * as Field from '#lib/components/ui/field/index.js';
	import Separator from '#lib/components/ui/separator/separator.svelte';
	import { Switch } from '#lib/components/ui/switch/index.js';
	import { Button, buttonVariants } from '#lib/components/ui/button/index.js';
	import { Input } from '#lib/components/ui/input/index.js';
	import { Label } from '#lib/components/ui/label/index.js';
	import {
		getHealthReminderPreferences,
		updateHealthReminderPreferences,
		type HealthReminderPreferences
	} from '#lib/api/health_reminder.ts';

	let { open = $bindable() } = $props();

	let editingPreferences: HealthReminderPreferences | null = $state(null);

	$effect(async () => {
		if (open) {
			editingPreferences = await getHealthReminderPreferences();
		}
	});

	async function onSubmit() {
		await updateHealthReminderPreferences(editingPreferences!);
		open = false;
	}
</script>

<Dialog.Root bind:open>
	<form>
		<Dialog.Content class="sm:max-w-sm">
			<Dialog.Header>
				<Dialog.Title>Health timer settings</Dialog.Title>
			</Dialog.Header>
			<Field.Group class="gap-8">
				{#if editingPreferences !== null}
					<Field.Field>
						<Label for="sitting-duration">Sitting duration</Label>
						<div class="flex items-center gap-2">
							<Input
								id="sitting-duration"
								type="number"
								bind:value={editingPreferences!.sitDuration}
							/>
							<p>min</p>
						</div>
					</Field.Field>
					<Field.Field>
						<Label for="standing-duration">Standing duration</Label>
						<div class="flex items-center gap-2">
							<Input
								id="standing-duration"
								type="number"
								bind:value={editingPreferences!.standDuration}
							/>
							<p>min</p>
						</div>
					</Field.Field>
					<Field.Field>
						<Label for="sitting-profile-id">Main sitting profile ID</Label>
						<div class="flex items-center gap-2">
							<Input
								id="sitting-profile-id"
								bind:value={editingPreferences!.mainSittingProfileId}
							/>
						</div>
					</Field.Field>
					<Field.Field>
						<Label for="standing-profile-id">Main standing profile ID</Label>
						<div class="flex items-center gap-2">
							<Input
								id="standing-profile-id"
								bind:value={editingPreferences!.mainStandingProfileId}
							/>
						</div>
					</Field.Field>
					<Separator />
					<Field.Field orientation="horizontal">
						<Field.Content>
							<Field.Label for="is-enabled">Enabled</Field.Label>
							<Field.Description>
								Determines if health reminder is started automatically on desk check-in
							</Field.Description>
						</Field.Content>
						<Switch id="is-enabled" bind:checked={editingPreferences!.isEnabled} />
					</Field.Field>
					<Field.Field orientation="horizontal">
						<Field.Content>
							<Field.Label for="auto-height">Automatic height adjustment</Field.Label>
							<Field.Description>
								Automatically switch between desk profiles when each interval ends.
							</Field.Description>
						</Field.Content>
						<Switch
							id="auto-height"
							disabled={!editingPreferences!.isEnabled}
							bind:checked={editingPreferences!.isAutomatic}
						/>
					</Field.Field>
					<Field.Field>
						<Field.Content>
							<Field.Label for="auto-warning">Adjustment warning</Field.Label>
							<Field.Description>
								How long before an automatic adjustment should you be warned?
							</Field.Description>
							<div class="flex items-center gap-2">
								<Input
									id="auto-warning"
									type="number"
									disabled={!editingPreferences!.isEnabled || !editingPreferences!.isAutomatic}
									bind:value={editingPreferences!.warningDuration}
								/>
								<p>seconds</p>
							</div>
						</Field.Content>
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
