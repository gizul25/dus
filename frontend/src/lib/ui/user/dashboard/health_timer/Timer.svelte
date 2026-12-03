<script lang="ts">
	import Button from '#lib/components/ui/button/button.svelte';
	import { RiPauseLargeFill } from 'remixicon-svelte';

	const cx = 50;
	const cy = 50;
	const radius = 45;
	const strokeWidth = 8;

	let { isCheckedIn, totalDuration, timeRemaining, isPaused } = $props();

	let remainingPercentage = $derived(
		totalDuration > 0 ? (timeRemaining/totalDuration) * 100 : 0);

	let minutes = $derived(timeRemaining / 60);
	let seconds = $derived(timeRemaining % 60);
	let formattedTime = $derived(`${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`);
</script>

	<div class="relative w-full">
		<svg viewBox={`0 0 100 100`} class="h-48 w-full -rotate-90" role="img" aria-label="Timer">
			<circle {cx} {cy} r={radius} fill="none" stroke-width={strokeWidth} class="stroke-muted" />
			{#if isCheckedIn}
			<circle
				{cx}
				{cy}
				transform="translate(0 100) scale(1 -1)"
				pathLength="100"
				stroke-dasharray={`${remainingPercentage} 100`}
				r={radius}
				fill="none"
				stroke-width={strokeWidth}
				class="stroke-primary transition-[stroke-dasharray] duration-300"
			/>
			{/if}
		</svg>
		<div class="absolute inset-0 grid grid-rows-[1fr_auto_1fr] justify-items-center gap-1">
			<p class="text-sm text-muted-foreground self-end">{isCheckedIn ? 'Sitting' : 'Inactive'}</p>
			<p class="text-4xl font-semibold tabular-nums">{isCheckedIn ? formattedTime : '--:--'}</p>
			<Button variant="ghost" size="icon" disabled={!isCheckedIn} class="font-bold self-start"><RiPauseLargeFill /></Button>
		</div>

	</div>
