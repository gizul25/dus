<script lang="ts">
	import * as Card from '#lib/components/ui/card';
	import { Button } from '#lib/components/ui/button';
	import type { Room } from '../types';

	interface Props {
		room: Room;
		recentColors: string[];
		onRename: (name: string) => void;
		onColorChange: (color: string | undefined) => void;
		onDelete: () => void;
		onClose: () => void;
	}

	let { room, recentColors, onRename, onColorChange, onDelete, onClose }: Props = $props();

	let draftName = $state(room.name);
	let draftHex = $state(room.color ?? '');
	let hexError = $state('');

	const palette = ['#a7f3d0', '#bfdbfe', '#fde68a', '#fecaca', '#ddd6fe', '#e5e7eb'];

	function commitName() {
		if (draftName.trim() && draftName !== room.name) onRename(draftName.trim());
	}

	function pick(color: string | undefined) {
		onColorChange(color);
		draftHex = color ?? '';
		hexError = '';
	}

	function commitHex() {
		const v = draftHex.trim();
		if (!v) { pick(undefined); return; }
		const withHash = v.startsWith('#') ? v : `#${v}`;
		if (!/^#?[0-9a-fA-F]{3}([0-9a-fA-F]{3})?$/.test(withHash)) {
			hexError = 'Invalid hex';
			return;
		}
		const normalized = withHash.length === 4
			? `#${withHash[1]}${withHash[1]}${withHash[2]}${withHash[2]}${withHash[3]}${withHash[3]}`
			: withHash.toLowerCase();
		hexError = '';
		pick(normalized);
	}
</script>

<Card.Root class="w-64 shadow-xl">
	<Card.Header class="cursor-move pb-1" data-drag-handle>
		<div class="flex items-start justify-between gap-2">
			<Card.Title class="text-sm">Room</Card.Title>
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
			/>
		</label>

		{#if recentColors.length > 0}
			<div>
				<span class="text-muted-foreground">Recent</span>
				<div class="mt-1 flex flex-wrap gap-1.5">
					{#each recentColors as c (c)}
						<button
							type="button"
							class="h-5 w-5 rounded border {room.color === c ? 'border-primary ring-1 ring-primary' : 'border-border'}"
							style="background:{c}"
							onclick={() => pick(c)}
							title={c}
						></button>
					{/each}
				</div>
			</div>
		{/if}

		<div>
			<span class="text-muted-foreground">Palette</span>
			<div class="mt-1 flex flex-wrap gap-1.5">
				<button
					type="button"
					class="h-5 w-5 rounded border {!room.color ? 'border-primary ring-1 ring-primary' : 'border-border'}"
					style="background:transparent"
					onclick={() => pick(undefined)}
					title="Default"
				></button>
				{#each palette as c (c)}
					<button
						type="button"
						class="h-5 w-5 rounded border {room.color === c ? 'border-primary ring-1 ring-primary' : 'border-border'}"
						style="background:{c}"
						onclick={() => pick(c)}
						title={c}
					></button>
				{/each}
			</div>
		</div>

		<label class="block">
			<span class="text-muted-foreground">Custom hex</span>
			<div class="mt-1 flex gap-1">
				<input
					class="w-full rounded border border-border bg-background px-2 py-1 text-xs font-mono"
					bind:value={draftHex}
					onchange={commitHex}
					onblur={commitHex}
					placeholder="#22c55e"
				/>
				{#if room.color}
					<span class="h-7 w-7 shrink-0 rounded border border-border" style="background:{room.color}"></span>
				{/if}
			</div>
			{#if hexError}
				<span class="mt-1 block text-[10px] text-destructive">{hexError}</span>
			{/if}
		</label>

		<p class="text-muted-foreground">{room.cells.length} cells</p>
		<Button size="sm" variant="destructive" onclick={onDelete}>Delete room</Button>
	</Card.Content>
</Card.Root>