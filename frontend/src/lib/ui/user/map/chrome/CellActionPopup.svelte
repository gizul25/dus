<script lang="ts">
	import * as Card from '#lib/components/ui/card';
	import { Button } from '#lib/components/ui/button';

	interface Props {
		gx: number;
		gy: number;
		onAddDesk: () => void;
		onAddRoom: () => void;
		onClose: () => void;
	}

	let { gx, gy, onAddDesk, onAddRoom, onClose }: Props = $props();
</script>

<Card.Root class="w-52 shadow-xl">
	<Card.Header class="cursor-move pb-1" data-drag-handle>
		<div class="flex items-start justify-between gap-2">
			<Card.Title class="text-sm">Cell {gx}, {gy}</Card.Title>
			<button
				type="button"
				data-no-drag
				class="-mr-1 -mt-1 rounded p-1 text-muted-foreground hover:bg-muted hover:text-foreground"
				onclick={onClose}
				aria-label="Close"
			>✕</button>
		</div>
	</Card.Header>
	<Card.Content class="flex flex-col gap-1.5 text-xs">
		<Button size="sm" variant="outline" onclick={onAddDesk}>Add desk here</Button>
		<Button size="sm" variant="outline" onclick={onAddRoom}>Add room here</Button>
	</Card.Content>
</Card.Root>