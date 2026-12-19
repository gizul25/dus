<script lang="ts">
	import type { LayoutProps } from "./$types";

	let { children }: LayoutProps = $props();
	let loading = $state(true);

	onMount(async () => {
		try {
			const response = await fetch('/api/users/me', { credentials: 'include' });

			if (response.status === 401) {
				await goto('/login');
				return;
			}

			if (!response.ok) {
				throw new Error('Could not verify authentication');
			}

			loading = false;
			
		} catch (error) {
			console.error('Authentication check failed:', error);
			await goto('/login');
		}
	});
</script>

{@render children()}
