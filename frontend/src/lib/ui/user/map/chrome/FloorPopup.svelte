<script lang="ts">
	import * as Card from '#lib/components/ui/card';
	import Button from '#lib/components/ui/button/button.svelte';
	import type { Floor } from '../types';

	interface Props {
		floor: Floor;
		canDelete: boolean;
		onRename: (name: string) => void;
		onReset: () => void;
		onDelete: () => void;
		onClose: () => void;
	}

	let { floor, canDelete, onRename, onReset, onDelete, onClose }: Props = $props();

	let draftName = $state(floor.name);

	const canReset = $derived(floor.rooms.length > 0 || floor.desks.length > 0);

	function commitName() {
		const v = draftName.trim();
		if (v && v !== floor.name) {
			onRename(v);
		}
	}

	function handleReset() {
		if (confirm(`Reset "${floor.name}" to empty? All rooms and desks will be removed.`)) {
			onReset();
		}
	}

	function handleDelete() {
		if (!canDelete) {
			return;
		}
		if (confirm(`Delete "${floor.name}"? You can undo with Ctrl+Z.`)) {
			onDelete();
		}
	}
</script>

<Card.Root class="w-72 shadow-2xl">
	<Card.Header class="pb-1">
		<div class="flex items-start justify-between gap-2">
			<Card.Title class="text-sm">Floor settings</Card.Title>
			<button
				type="button"
				data-no-drag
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
				bind:value={draftName}
				onchange={commitName}
				onblur={commitName}
				onkeydown={(e) => {
					if (e.key === 'Enter') {
						e.preventDefault();
						commitName();
					}
				}}
			/>
		</label>

		<p class="text-muted-foreground">
			{floor.rooms.length} room{floor.rooms.length === 1 ? '' : 's'} ·
			{floor.desks.length} desk{floor.desks.length === 1 ? '' : 's'}
		</p>

		<div class="flex flex-col gap-1.5 pt-1">
			{#if canReset}
				<Button size="sm" variant="outline" onclick={handleReset}>
					Reset to empty
				</Button>
			{/if}
			<Button
				size="sm"
				variant="destructive"
				onclick={handleDelete}
				disabled={!canDelete}
			>
				Delete floor
			</Button>
			{#if !canDelete}
				<p class="text-[10px] text-muted-foreground">Can't delete the only floor.</p>
			{/if}
		</div>
	</Card.Content>
</Card.Root>