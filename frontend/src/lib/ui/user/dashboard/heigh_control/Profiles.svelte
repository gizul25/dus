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
	let isManagingProfiles = $state(false);
	let editProfileDialogOpen = $state(false);
	let addProfileDialogOpen = $state(false);
	let selectedProfile = $state<Profile | null>(null);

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

<div class="flex flex-col gap-2">
	<div class="flex items-center justify-between">
		<p class="font-medium">Height Profiles</p>
		<div class="flex gap-1 p-2">
			<Button
				onclick={() => (addProfileDialogOpen = true)}
				variant="ghost"
				size="icon-sm"
				class="size-6"><RiAddCircleLine /></Button
			>
			<Button
				onclick={() => (isManagingProfiles = !isManagingProfiles)}
				variant="ghost"
				size="icon-sm"
				class="size-6"><RiSettings4Line /></Button
			>
		</div>
	</div>

	<!-- Sit and Stand Profiles -->
	<div class="grid grid-cols-2 gap-2 pb-2">
		{#each defaultProfiles as profile}
			<div class="relative">
				<Button
					onclick={() => (targetHeight = profile.height)}
					variant="secondary"
					class="flex h-auto w-full flex-col items-start gap-2 rounded-lg p-4"
					disabled={!isCheckedIn || isManagingProfiles}
				>
					<p class="text-sm text-muted-foreground">{profile.name}</p>
					<p class="text-xl font-semibold tabular-nums">{profile.height} cm</p>
				</Button>
				{#if isManagingProfiles}
					<Button
						onclick={() => {editProfileDialogOpen = true, selectedProfile = profile}}
						variant="ghost"
						size="icon-xs"
						class="absolute right-2 top-2 text-muted-foreground hover:text-foreground"><RiPencilLine /></Button
					>
				{/if}
			</div>
		{/each}
	</div>

	<!-- Custom Profiles -->
	<ScrollArea class="max-h-[155px]">
		<div class="flex flex-col gap-2">
			{#each customProfiles as profile}
				<div class="flex items-center gap-1 relative">
					<Button
						onclick={() => (targetHeight = profile.height)}
						variant="secondary"
						class="flex w-full items-center justify-between rounded-md py-5.5 {isManagingProfiles ? 'pr-20' : ''}"
						disabled={!isCheckedIn || isManagingProfiles}>
						<p>{profile.name}</p>
						<p>{profile.height} cm</p>
					</Button>

					{#if isManagingProfiles}
					<div class="absolute right-2 top-2">
						<Button
							onclick={() => (editProfileDialogOpen = true, selectedProfile = profile)}
							variant="ghost"
							size="icon-xs"
							class="text-muted-foreground hover:text-foreground"><RiPencilLine /></Button>
						<Button
							variant="ghost"
							size="icon-xs"
							class="text-muted-foreground hover:text-destructive"><RiDeleteBinLine /></Button
						>
					</div>
					{/if}
				</div>
			{/each}
		</div>
	</ScrollArea>
	<EditProfileDialog bind:open={editProfileDialogOpen} profile={selectedProfile} />
	<AddProfileDialog bind:open={addProfileDialogOpen} />
</div>
