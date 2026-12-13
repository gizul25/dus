<script lang="ts">
	import * as Select from '#lib/components/ui/select/index.js';

	let { value = $bindable() } = $props();

	const statuses = [
		{ value: 'online', label: 'Online' },
		{ value: 'do not disturb', label: 'Do not disturb' },
		{ value: 'away', label: 'Away' }
	];
</script>

<Select.Root type="single" bind:value>
	<Select.Trigger class="w-fit">
		<!-- TODO: it doesn't seem to pick up label until it is interacted with -->
		<Select.Value/>
	</Select.Trigger>
	<Select.Content>
		{#each statuses as status (status.value)}
			<Select.Item value={status.value} label={status.label}>
				{status.label}
			</Select.Item>
		{/each}
	</Select.Content>
</Select.Root>
