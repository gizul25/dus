<script lang="ts">
    import * as Select from '#lib/components/ui/select/index.js';
	import CheckInDialog from './CheckInDialog.svelte';


	const statuses = [
		{ value: "online", label: "Online" },
		{ value: "do-not-disturb", label: "Do not disturb" },
		{ value: "away", label: "Away" },
	];

	let value = $state("Online");

</script>

<Select.Root type="single" bind:value>
 <Select.Trigger class="w-fit">
  <Select.Value />
 </Select.Trigger>
 <Select.Content>
    {#each statuses as status (status.value)}
				<Select.Item value={status.value} label={status.label}>
					{status.label}
				</Select.Item>
			{/each}
 </Select.Content>
</Select.Root>