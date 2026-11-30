<script lang="ts">
	import Button from '#lib/components/ui/button/button.svelte';
	import * as Card from '#lib/components/ui/card/index.js';
	import Separator from '../../../../components/ui/separator/separator.svelte';
	import AvailabilitySelect from './AvailabilitySelect.svelte';
</script>

<Card.Root class="h-full gap-2 py-2">
	<Card.Header class="border-b [.border-b]:pb-2">
		<Card.Title class="text-base font-medium">My Session</Card.Title>
	</Card.Header>
	<Card.Content class="flex flex-1 flex-col justify-center gap-4 py-2">
		<div class="flex flex-col items-start gap-1">
			<p class="text-sm text-muted-foreground">Checked in at</p>
			<p class="text-2xl font-semibold">Desk B019</p>
		</div>
		<Separator />
		<div class="flex items-center justify-between gap-2">
			<p class="text-sm text-muted-foreground">Session time</p>
			<p class="text-xl font-semibold tabular-num">08:23</p>
		</div>
		<div class="flex items-center justify-between gap-2">
			<p class="text-sm text-muted-foreground">Availability</p>
			<AvailabilitySelect />
		</div>
	</Card.Content>
	<Card.Footer class="justify-center p-2">
			<Button variant="outline" class="">Check out</Button>
	</Card.Footer>
</Card.Root>
