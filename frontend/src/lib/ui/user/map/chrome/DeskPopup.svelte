<script lang="ts">
	import * as Card from '#lib/components/ui/card';
	import { Button } from '#lib/components/ui/button';
	import type { Desk } from '../types';
	import { ROTATION_STEP } from '../constants';

	interface Props {
		desk: Desk;
		editable: boolean;
		onRotate: (deg: number) => void;
		onDelete: () => void;
		onClose: () => void;
	}

	let { desk, editable, onRotate, onDelete, onClose }: Props = $props();

	const rows = $derived([
		{ label: 'Status', value: desk.occupied ? 'Occupied' : 'Free', accent: desk.occupied ? 'text-destructive' : 'text-emerald-600 dark:text-emerald-400' },
		{ label: 'Temperature', value: `${desk.temperature.toFixed(1)} °C` },
		{ label: 'Humidity', value: `${desk.humidity.toFixed(0)} %` },
		{ label: 'Light', value: `${(desk.light * 100).toFixed(0)} %` },
		{ label: 'Errors this week', value: String(desk.errorsWeek) },
		{ label: 'Warnings this week', value: String(desk.warningsWeek) },
		{ label: 'Usage this week', value: `${Math.round(desk.usageMinutesWeek / 60)} h` }
	]);

	function rotate(dir: 1 | -1) {
		const step = Math.round(desk.rotation / ROTATION_STEP);
		onRotate((((step + dir) % 16 + 16) % 16) * ROTATION_STEP);
	}
</script>

<Card.Root class="w-64 shadow-xl">
	<Card.Header class="cursor-move pb-1" data-drag-handle>
		<div class="flex items-start justify-between gap-2">
			<Card.Title class="text-sm">{desk.name}</Card.Title>
			<button
				type="button"
				data-no-drag
				class="-mr-1 -mt-1 rounded p-1 text-muted-foreground hover:bg-muted hover:text-foreground"
				onclick={onClose}
				aria-label="Close"
			>✕</button>
		</div>
	</Card.Header>
	<Card.Content class="space-y-1 text-xs">
		{#each rows as r (r.label)}
			<div class="flex items-center justify-between gap-2">
				<span class="text-muted-foreground">{r.label}</span>
				<span class="tabular-nums {r.accent ?? 'font-medium'}">{r.value}</span>
			</div>
		{/each}
		{#if editable}
			<div class="mt-2 flex items-center justify-between border-t border-border pt-2">
				<span class="text-muted-foreground">Rotation</span>
				<div class="flex items-center gap-1">
					<Button size="sm" variant="outline" class="h-6 w-6 p-0" onclick={() => rotate(-1)}>↺</Button>
					<span class="w-10 text-center font-mono tabular-nums">{desk.rotation}°</span>
					<Button size="sm" variant="outline" class="h-6 w-6 p-0" onclick={() => rotate(1)}>↻</Button>
				</div>
			</div>
			<div class="pt-1">
				<Button size="sm" variant="destructive" onclick={onDelete}>Delete desk</Button>
			</div>
		{/if}
	</Card.Content>
</Card.Root>