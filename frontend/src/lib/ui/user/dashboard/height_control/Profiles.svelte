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
	import {
		createDeskProfile,
		deleteDeskProfile,
		getDeskProfiles,
		updateDeskProfile,
		type DeskProfile,
		type DeskProfileChange
	} from '#lib/api/desk_profile.ts';

	let { isCheckedIn, targetHeight = $bindable() } = $props();
	let isManagingProfiles = $state(false);
	let editProfileDialogOpen = $state(false);
	let addProfileDialogOpen = $state(false);
	let selectedProfile = $state<DeskProfile | null>(null);

	let profiles = $state<DeskProfile[]>([]);

	let defaultProfiles = $derived(profiles.filter((profile) => profile.isDefault));
	let customProfiles = $derived(profiles.filter((profile) => !profile.isDefault));

	async function updateProfiles() {
		profiles = await getDeskProfiles();
	}

	async function requestAddProfile(profile: DeskProfileChange) {
		await createDeskProfile(profile);
		await updateProfiles();
	}

	async function requestUpdateProfile(id: string, profile: DeskProfileChange) {
		await updateDeskProfile(id, profile);
		await updateProfiles();
	}

	async function requestDeleteProfile(id: string) {
		await deleteDeskProfile(id);
		await updateProfiles();
	}

	$effect(async () => {
		await updateProfiles();
	});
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
					// TODO: see how it handles decimal values
					onclick={() => (targetHeight = profile.deskHeightMm / 10)}
					variant="secondary"
					class="flex h-auto w-full flex-col items-start gap-2 rounded-lg p-4"
					disabled={!isCheckedIn || isManagingProfiles}
				>
					<p class="text-sm text-muted-foreground">{profile.name}</p>
					<p class="text-xl font-semibold tabular-nums">{profile.deskHeightMm / 10} cm</p>
				</Button>
				{#if isManagingProfiles}
					<Button
						onclick={() => {
							((editProfileDialogOpen = true), (selectedProfile = profile));
						}}
						variant="ghost"
						size="icon-xs"
						class="absolute top-2 right-2 text-muted-foreground hover:text-foreground"
						><RiPencilLine /></Button
					>
				{/if}
			</div>
		{/each}
	</div>

	<!-- Custom Profiles -->
	<ScrollArea class="max-h-[155px]">
		<div class="flex flex-col gap-2">
			{#each customProfiles as profile}
				<div class="relative flex items-center gap-1">
					<Button
						onclick={() => (targetHeight = profile.deskHeightMm / 10)}
						variant="secondary"
						class="flex w-full items-center justify-between rounded-md py-5.5 {isManagingProfiles
							? 'pr-20'
							: ''}"
						disabled={!isCheckedIn || isManagingProfiles}
					>
						<p>{profile.name}</p>
						<p>{profile.deskHeightMm / 10} cm</p>
					</Button>

					{#if isManagingProfiles}
						<div class="absolute top-2 right-2">
							<Button
								onclick={() => ((editProfileDialogOpen = true), (selectedProfile = profile))}
								variant="ghost"
								size="icon-xs"
								class="text-muted-foreground hover:text-foreground"><RiPencilLine /></Button
							>
							<Button
								onclick={() => requestDeleteProfile(profile.id)}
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
	<EditProfileDialog
		bind:open={editProfileDialogOpen}
		profile={selectedProfile}
		{requestUpdateProfile}
	/>
	<AddProfileDialog bind:open={addProfileDialogOpen} {requestAddProfile} />
</div>
