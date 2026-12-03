<script lang="ts">
	import Button from '#lib/components/ui/button/button.svelte';
	import ScrollArea from '#lib/components/ui/scroll-area/scroll-area.svelte';
	import {
		RiSettings4Line,
		RiDeleteBinLine,
		RiPencilLine,
		RiAddCircleLine
	} from 'remixicon-svelte';
	import AddProfileDialog from './AddProfileDialog.svelte';
	import EditProfileDialog from './EditProfileDialog.svelte';

	let { isCheckedIn, targetHeight = $bindable() } = $props();
	let isEditing = $state(false);
	let editProfileDialogOpen = $state(false);
	let addProfileDialogOpen = $state(false);

	// mockup data
	interface Profile {
		id: number;
		name: string;
		height: number;
		isDefault: boolean;
	}

	let profiles = $state<Profile[]>([
		{ id: 1, name: 'Sitting', height: 68, isDefault: true },
		{ id: 2, name: 'Standing', height: 105, isDefault: true },
		{ id: 3, name: 'Reading', height: 72, isDefault: false },
		{ id: 4, name: 'Meeting', height: 80, isDefault: false }
	]);

	let defaultProfiles = $derived(profiles.filter((profile) => profile.isDefault));
	let customProfiles = $derived(profiles.filter((profile) => !profile.isDefault));

</script>

<div class="flex flex-col">
	<div class="flex items-center justify-between">
		<p class="font-medium">Height Profiles</p>
		<div class="flex gap-1 p-2">
			<Button
				onclick={() => (addProfileDialogOpen = true)}
				variant="ghost"
				size="icon-sm"
				class="size-6"><RiAddCircleLine /></Button>
			<Button onclick={() => (isEditing = !isEditing)} variant="ghost" size="icon-sm" class="size-6"
				><RiSettings4Line /></Button>
		</div>
	</div>

	<!-- Sit and Stand Profiles -->
	<div class="grid grid-cols-2 gap-2 pb-2">
		{#each defaultProfiles as profile}
			<Button
				onclick={() => (targetHeight = profile.height)}
				variant="secondary"
				class="flex h-auto flex-col items-start gap-2 rounded-lg p-4"
				disabled={!isCheckedIn}>
				<p class="text-sm text-muted-foreground">{profile.name}</p>
				<p class="text-xl font-semibold tabular-nums">{profile.height} cm</p>
			</Button>
		{/each}
	</div>

	<!-- Custom Profiles -->
	<ScrollArea class="max-h-[315px]">
		<div class="flex flex-col gap-2">
			{#each customProfiles as profile}
				<div class="flex items-center gap-1">
						<Button
							onclick={() => (targetHeight = profile.height)}
							variant="secondary"
							class="flex-1 items-center justify-between rounded-md"
							disabled={!isCheckedIn}>
							<p>{profile.name}</p>
							<p>{profile.height} cm</p>
						</Button>
						{#if isEditing}
							<Button
								onclick={() => (editProfileDialogOpen = true)}
								variant="ghost"
								size="icon-xs"
								class="text-muted-foreground hover:text-foreground"><RiPencilLine /></Button>
							<Button
								variant="ghost"
								size="icon-xs"
								class="text-muted-foreground hover:text-destructive"><RiDeleteBinLine /></Button>
						{/if}
				</div>
			{/each}
		</div>
	</ScrollArea>
	<EditProfileDialog bind:open={editProfileDialogOpen} />
	<AddProfileDialog bind:open={addProfileDialogOpen} />
</div>
