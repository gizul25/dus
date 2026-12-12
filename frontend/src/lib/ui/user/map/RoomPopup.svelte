<script lang="ts">
	import * as Card from '#lib/components/ui/card';
	import { Button } from '#lib/components/ui/button';
	import type { Room } from './types';

	interface Props {
		room: Room;
		onRename: (name: string) => void;
		onDelete: () => void;
		onClose: () => void;
	}
	let { room, onRename, onDelete, onClose }: Props = $props();

	let draft = $state(room.name);

	function commit() {
		if (draft.trim() && draft !== room.name) onRename(draft.trim());
	}
</script>

<Card.Root class="w-56 shadow-xl">
	<Card.Header class="pb-1">
		<div class="flex items-start justify-between gap-2">
			<Card.Title class="text-sm">Room</Card.Title>
			<button
				type="button"
				class="-mr-1 -mt-1 rounded p-1 text-muted-foreground hover:bg-muted hover:text-foreground"
				onclick={onClose}
				aria-label="Close"
			>✕</button>
		</div>
	</Card.Header>
	<Card.Content class="space-y-2 text-xs">
		<label class="block">
			<span class="text-muted-foreground">Name</span>
			<input
				class="mt-1 w-full rounded border border-border bg-background px-2 py-1 text-xs"
				bind:value={draft}
				onchange={commit}
				onblur={commit}
			/>
		</label>
		<p class="text-muted-foreground">{room.cells.length} cells</p>
		<Button size="sm" variant="destructive" onclick={onDelete}>Delete room</Button>
	</Card.Content>
</Card.Root>