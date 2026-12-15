<script lang="ts">
	import * as Dialog from '#lib/components/ui/dialog/index.js';
	import * as Field from '#lib/components/ui/field/index.js';
	import { Button, buttonVariants } from '#lib/components/ui/button/index.js';
	import { Input } from '#lib/components/ui/input/index.js';
	import { Label } from '#lib/components/ui/label/index.js';

	let { open = $bindable() } = $props();
	let currentPassword = $state('');
	let newPassword = $state('');
	let errorMessage = $state('');
	let successMessage = $state('');
	let isSubmitting = $state(false);

	$effect(() => { if (open) resetForm(); });

	async function changePassword(event) {
		event.preventDefault();

		errorMessage = '';
		successMessage = '';
		isSubmitting = true;

		if (!currentPassword || !newPassword) {
			errorMessage = 'Fill both fields to change your password.'
			isSubmitting = false;
			return;
		}

		const response = await fetch('/api/users/me/password', {
			method: 'PUT',
			credentials: 'include',
			headers: {
				'Content-Type': 'application/json'
			},
			body: JSON.stringify({
				current_password: currentPassword,
				new_password: newPassword
			})
		});

		if (!response.ok) {
			const data = await response.json();
			errorMessage = data.detail || 'Password change unsuccessful';
			isSubmitting = false;
			return;
		}

		successMessage = 'Password changed successfully!';
		currentPassword = '';
		newPassword = '';
		isSubmitting = false;
	}

	function resetForm() {
		errorMessage = '';
		successMessage = '';
		currentPassword = '';
		newPassword = '';
	}
</script>

<Dialog.Root bind:open>
	<form>
		<Dialog.Content class="sm:max-w-sm">
			<Dialog.Header>
				<Dialog.Title>Change Password</Dialog.Title>
			</Dialog.Header>
			<Field.Group>
				<Field.Field>
					<Label for="current-password">Current password</Label>
					<Input id="current-password" type="password" bind:value={currentPassword} />
				</Field.Field>
				<Field.Field>
					<Label for="new-password">New password</Label>
					<Input id="new-password" type="password" bind:value={newPassword} />
				</Field.Field>
			</Field.Group>
			{#if errorMessage}
				<p class="text-destructive">{errorMessage}</p>
			{/if}
			{#if successMessage}
				<p class="text-green-600">{successMessage}</p>
			{/if}
			<Dialog.Footer>
				<Dialog.Close type="button" class={buttonVariants({ variant: 'outline' })}>
					Cancel
				</Dialog.Close>
				<Button type="submit" disabled={isSubmitting} onclick={changePassword}
					>Change password</Button
				>
			</Dialog.Footer>
		</Dialog.Content>
	</form>
</Dialog.Root>
