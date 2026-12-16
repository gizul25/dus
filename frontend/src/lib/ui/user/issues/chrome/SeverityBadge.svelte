<script lang="ts">
	import type { Severity } from '../types';

	interface Props {
		severity: Severity;
		className?: string;
	}

	let { severity, className = '' }: Props = $props();

	const config: Record<Severity, { label: string; cls: string }> = {
		info: {
			label: 'Info',
			cls: 'border-sky-500/30 bg-sky-500/15 text-sky-600 dark:text-sky-400'
		},
		warning: {
			label: 'Warning',
			cls: 'border-amber-500/30 bg-amber-500/15 text-amber-600 dark:text-amber-400'
		},
		error: {
			label: 'Error',
			cls: 'border-red-500/30 bg-red-500/15 text-red-600 dark:text-red-400'
		},
		fatal: {
			label: 'Fatal',
			cls: 'border-red-800/50 bg-red-900/25 text-red-800 dark:border-red-700/50 dark:bg-red-900/40 dark:text-red-300'
		},
		'user-reported': {
			label: 'User',
			cls: 'border-purple-500/30 bg-purple-500/15 text-purple-600 dark:text-purple-400'
		}
	};

	const c = $derived(config[severity]);
</script>

<span
	class="inline-flex w-22 shrink-0 items-center justify-center whitespace-nowrap rounded-full border px-2 py-1 text-[12px] font-bold uppercase tracking-wider {c.cls} {className}"
>
	{c.label}
</span>