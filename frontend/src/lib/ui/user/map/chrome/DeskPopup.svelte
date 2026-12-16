<script lang="ts">
	import * as Card from '#lib/components/ui/card';
	import Button from '#lib/components/ui/button/button.svelte';
	import type { Desk, Chairs } from '../types';
	import { ROTATION_STEP } from '../constants';

	interface Props {
		desk: Desk;
		editable: boolean;
		onRotate: (deg: number) => void;
		onChairsChange: (chairs: Chairs) => void;
		onDelete: () => void;
		onClose: () => void;
	}

	let { desk, editable, onRotate, onChairsChange, onDelete, onClose }: Props = $props();

	let now = $state(Date.now());
	$effect(() => {
		const interval = setInterval(() => (now = Date.now()), 1000);
		return () => clearInterval(interval);
	});

	const occupiedDuration = $derived.by(() => {
		if (!desk.occupied_since) {
			return null;
		}
		const ms = now - new Date(desk.occupied_since).getTime();
		if (ms < 60000) {
			return 'just now';
		}
		const min = Math.floor(ms / 60000);
		if (min < 60) {
			return `${min}m`;
		}
		const hr = Math.floor(min / 60);
		const rem = min % 60;
		return rem > 0 ? `${hr}h ${rem}m` : `${hr}h`;
	});

	const rows = $derived([
		{ label: 'Temperature', value: `${desk.temperature.toFixed(1)} °C` },
		{ label: 'Humidity', value: `${desk.humidity.toFixed(0)} %` },
		{ label: 'Light', value: `${(desk.light * 100).toFixed(0)} %` },
		{ label: 'Errors this week', value: String(desk.errorsWeek) },
		{ label: 'Warnings this week', value: String(desk.warningsWeek) },
		{ label: 'Usage this week', value: `${Math.round(desk.usageMinutesWeek / 60)} h` }
	]);

	const maxN = $derived(Math.max(0, Math.floor(desk.pw / 50)));
	const maxS = $derived(Math.max(0, Math.floor(desk.pw / 50)));
	const maxE = $derived(Math.max(0, Math.floor(desk.ph / 50)));
	const maxW = $derived(Math.max(0, Math.floor(desk.ph / 50)));

	function clamp(v: number, min: number, max: number): number {
		return Math.max(min, Math.min(max, v));
	}

	function rotate(dir: 1 | -1) {
		const step = Math.round(desk.rotation / ROTATION_STEP);
		onRotate((((step + dir) % 16 + 16) % 16) * ROTATION_STEP);
	}

	function setChair(side: keyof Chairs, value: number, max: number) {
		const v = clamp(value || 0, 0, max);
		onChairsChange({ ...desk.chairs, [side]: v });
	}
</script>

<Card.Root class="w-72 shadow-xl">
	<Card.Header class="cursor-move pb-1" data-drag-handle>
		<div class="flex items-start justify-between gap-2">
			<Card.Title class="flex items-center gap-2 text-sm">
				{desk.name}
				{#if !desk.online}
					<span class="rounded-full border border-border bg-muted px-1.5 py-0.5 text-[9px] font-semibold uppercase tracking-wider text-muted-foreground">
						offline
					</span>
				{/if}
			</Card.Title>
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
		<div class="flex items-center justify-between gap-2">
			<span class="text-muted-foreground">Status</span>
			<span
				class="tabular-nums font-medium {desk.occupied
					? 'text-destructive'
					: 'text-emerald-600 dark:text-emerald-400'}"
			>
				{desk.occupied ? 'Occupied' : 'Free'}
			</span>
		</div>

		{#if desk.occupied && desk.occupied_by_user_name}
			<div class="flex items-center justify-between gap-2 border-t border-border pt-1">
				<span class="text-muted-foreground">Occupied by</span>
				<span class="font-medium">{desk.occupied_by_user_name}</span>
			</div>
			{#if occupiedDuration}
				<div class="flex items-center justify-between gap-2">
					<span class="text-muted-foreground">For</span>
					<span class="font-medium tabular-nums">{occupiedDuration}</span>
				</div>
			{/if}
		{/if}

		<div class="border-t border-border pt-1">
			{#each rows as r (r.label)}
				<div class="flex items-center justify-between gap-2">
					<span class="text-muted-foreground">{r.label}</span>
					<span class="font-medium tabular-nums">{r.value}</span>
				</div>
			{/each}
		</div>

		{#if editable}
			<div class="mt-2 border-t border-border pt-2">
				<div class="mb-1 flex items-baseline justify-between">
					<span class="font-medium">Chairs</span>
					<span class="text-[10px] text-muted-foreground">
						max {maxN}N · {maxE}E · {maxS}S · {maxW}W
					</span>
				</div>
				<div class="grid grid-cols-4 gap-1.5">
					<label class="block">
						<span class="text-[10px] uppercase text-muted-foreground">N</span>
						<input
							type="number"
							min="0"
							max={maxN}
							value={desk.chairs.n}
							oninput={(e) => setChair('n', parseInt(e.currentTarget.value), maxN)}
							class="w-full rounded border border-border bg-background px-1 py-0.5 text-xs"
						/>
					</label>
					<label class="block">
						<span class="text-[10px] uppercase text-muted-foreground">E</span>
						<input
							type="number"
							min="0"
							max={maxE}
							value={desk.chairs.e}
							oninput={(e) => setChair('e', parseInt(e.currentTarget.value), maxE)}
							class="w-full rounded border border-border bg-background px-1 py-0.5 text-xs"
						/>
					</label>
					<label class="block">
						<span class="text-[10px] uppercase text-muted-foreground">S</span>
						<input
							type="number"
							min="0"
							max={maxS}
							value={desk.chairs.s}
							oninput={(e) => setChair('s', parseInt(e.currentTarget.value), maxS)}
							class="w-full rounded border border-border bg-background px-1 py-0.5 text-xs"
						/>
					</label>
					<label class="block">
						<span class="text-[10px] uppercase text-muted-foreground">W</span>
						<input
							type="number"
							min="0"
							max={maxW}
							value={desk.chairs.w}
							oninput={(e) => setChair('w', parseInt(e.currentTarget.value), maxW)}
							class="w-full rounded border border-border bg-background px-1 py-0.5 text-xs"
						/>
					</label>
				</div>
			</div>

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