<script lang="ts">
	import * as Card from '#lib/components/ui/card';
	import { Button } from '#lib/components/ui/button';
	import type { IssueCreateInput, Severity } from '../types';
	import { issueStore } from '../store.svelte';

	let desk_id = $state(issueStore.desks[0]?.id ?? '');
	let severity = $state<Severity>('error');
	let reporter_user_id = $state<string>(issueStore.currentUserId);
	let error_code = $state('');
	let title = $state('');
	let description = $state('');
	let submitting = $state(false);
	let error = $state('');

	const severities: { value: Severity; label: string }[] = [
		{ value: 'info', label: 'Info' },
		{ value: 'warning', label: 'Warning' },
		{ value: 'error', label: 'Error' },
		{ value: 'fatal', label: 'Fatal' },
		{ value: 'user-reported', label: 'User-reported' }
	];

	async function submit(e: SubmitEvent) {
		e.preventDefault();
		if (!desk_id) {
			return;
		}
		submitting = true;
		error = '';
		try {
			const input: IssueCreateInput = {
				desk_id,
				reporter_user_id: reporter_user_id || null,
				severity,
				error_code: error_code.trim() || null,
				title: title.trim() || null,
				description: description.trim() || null
			};
			await issueStore.create(input);
			error_code = '';
			title = '';
			description = '';
		} catch (e) {
			error = e instanceof Error ? e.message : 'Failed to create issue';
		} finally {
			submitting = false;
		}
	}
</script>

<Card.Root>
	<Card.Header class="border-b [.border-b]:pb-2">
		<Card.Title class="text-sm">Report an issue</Card.Title>
	</Card.Header>
	<Card.Content class="pt-4">
		<form onsubmit={submit} class="space-y-3">
			<div class="grid grid-cols-1 gap-3 md:grid-cols-3">
				<label class="block text-xs">
					<span class="mb-1 block text-muted-foreground">Desk</span>
					<select
						bind:value={desk_id}
						class="w-full rounded border border-border bg-background px-2 py-1.5 text-sm"
					>
						{#each issueStore.desks as d (d.id)}
							<option value={d.id}>{d.name}</option>
						{/each}
					</select>
				</label>

				<label class="block text-xs">
					<span class="mb-1 block text-muted-foreground">Severity</span>
					<select
						bind:value={severity}
						class="w-full rounded border border-border bg-background px-2 py-1.5 text-sm"
					>
						{#each severities as s (s.value)}
							<option value={s.value}>{s.label}</option>
						{/each}
					</select>
				</label>

				<label class="block text-xs">
					<span class="mb-1 block text-muted-foreground">Reporter</span>
					<select
						bind:value={reporter_user_id}
						class="w-full rounded border border-border bg-background px-2 py-1.5 text-sm"
					>
						{#each issueStore.users as u (u.id)}
							<option value={u.id}>
								{u.name}{u.id === issueStore.currentUserId ? ' (me)' : ''}
							</option>
						{/each}
					</select>
				</label>
			</div>

			<div class="grid grid-cols-1 gap-3 md:grid-cols-3">
				<label class="block text-xs md:col-span-1">
					<span class="mb-1 block text-muted-foreground">Error code</span>
					<input
						bind:value={error_code}
						placeholder="E.g. E001"
						class="w-full rounded border border-border bg-background px-2 py-1.5 text-sm font-mono"
					/>
				</label>

				<label class="block text-xs md:col-span-2">
					<span class="mb-1 block text-muted-foreground">Title</span>
					<input
						bind:value={title}
						placeholder="Short summary"
						class="w-full rounded border border-border bg-background px-2 py-1.5 text-sm"
					/>
				</label>
			</div>

			<label class="block text-xs">
				<span class="mb-1 block text-muted-foreground">Description</span>
				<textarea
					bind:value={description}
					rows="2"
					placeholder="Optional details"
					class="w-full rounded border border-border bg-background px-2 py-1.5 text-sm"
				></textarea>
			</label>

			{#if error}
				<p class="text-xs text-destructive">{error}</p>
			{/if}

			<div class="flex items-center justify-end gap-2">
				<Button type="submit" size="sm" disabled={submitting || !desk_id}>
					{submitting ? 'Submitting…' : 'Report issue'}
				</Button>
			</div>
		</form>
	</Card.Content>
</Card.Root>