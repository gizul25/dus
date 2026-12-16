<script lang="ts">
	import type { HealthReminder } from '#lib/api/health_reminder.ts';
	import Button from '#lib/components/ui/button/button.svelte';
	import { timeDiffFormattedString } from '#lib/time_utils.ts';
	import { RiPauseLargeFill, RiPlayLargeFill } from 'remixicon-svelte';

	const cx = 50;
	const cy = 50;
	const radius = 45;
	const strokeWidth = 8;

	let {
		reminder,
		requestPause
	}: {
		reminder: HealthReminder | null;
		requestPause: (isUserPaused: boolean) => Promise<void>;
	} = $props();

	let remainingPercentage = $state(0);
	let formattedTime = $state('');

	function updateTimeStr() {
		if (reminder == null) {
			return;
		}
		const lastUnpausedDate = new Date(reminder.lastUnpausedAt);
		const dateNow = new Date();

		let passedMs = 0;

		if (!reminder.isPaused) {
			passedMs = dateNow - lastUnpausedDate + reminder.timeElapsedBeforePauseMs;
		} else {
			passedMs = reminder.timeElapsedBeforePauseMs;
		}

		if (passedMs > reminder.timeDurationMs) {
			passedMs = reminder.timeDurationMs;
		}
		let dateTimeDiff = Math.max(0, reminder.timeDurationMs - passedMs);
		// console.log({
		// 	'!reminder.isPaused': !reminder.isPaused,
		// 	'reminder.timeElapsedBeforePauseMs': reminder.timeElapsedBeforePauseMs,
		// 	passedMs: passedMs,
		// 	'reminder.timeDurationMs': reminder.timeDurationMs,
		// 	dateTimeDiff: dateTimeDiff,
		// 	'dateNow - lastUnpausedDate': (dateNow - lastUnpausedDate),
		// 	'reminder.lastUnpausedAt': reminder.lastUnpausedAt
		// });

		remainingPercentage = (1 - passedMs / reminder.timeDurationMs) * 100;
		formattedTime = timeDiffFormattedString(dateTimeDiff);
	}

	$effect(() => {
		const intervalId = setInterval(updateTimeStr, 200);

		return () => clearInterval(intervalId);
	});
</script>

<div class="relative w-full">
	<svg viewBox={`0 0 100 100`} class="pointer-events-none h-48 w-full -rotate-90">
		<circle {cx} {cy} r={radius} fill="none" stroke-width={strokeWidth} class="stroke-muted" />
		{#if reminder}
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
		<p class="self-end text-sm text-muted-foreground">
			{reminder ? reminder.nextProfileName : 'Inactive'}
		</p>
		<p class="text-4xl font-semibold tabular-nums">{reminder ? formattedTime : '--:--'}</p>
		<Button
			onclick={() => requestPause(!reminder?.isUserPaused)}
			variant="ghost"
			size="icon"
			disabled={!reminder}
			class="self-start font-bold"
		>
			{#if reminder?.isUserPaused ?? true}
				<RiPlayLargeFill />
			{:else}
				<RiPauseLargeFill />
			{/if}
		</Button>
	</div>
</div>
