<script lang="ts">
    import { onMount } from 'svelte';
    import { Button } from '#lib/components/ui/button';

    type Desk = {
        id: string;
        name: string;
        occupied: boolean;
        current_user: boolean;
    };

    let currentDeskId = $state<string | null>(null);
    let currentDesk = $derived(deskArray.find((desk) => desk.id === currentDeskId));
    let deskArray = $state<Desk[]>([]);

    let isLoading = $state(true);
    let loadError = $state<string | null>(null);
    let isCheckingOut = $state(false);
    let checkoutError = $state<string | null>(null);

    async function loadDeskData() {
        isLoading = true;
        loadError = null;

        try {
            const [deskResponse, userResponse] = await Promise.all([
                fetch('/api/desk/desks', { credentials: 'include' }),
                fetch('/api/desk/me', { credentials: 'include' })
            ]);

            if (!deskResponse.ok || !userResponse.ok) {
                throw new Error('Failed to load desk data');
            }

            deskArray = await deskResponse.json();

            const userDesk = await userResponse.json();
            currentDeskId = userDesk.desk_id;
        } catch {
            loadError = 'Could not load desk information.';
        } finally {
            isLoading = false;
        }
    }

    onMount(() => {
        void loadDeskData();
    });

    async function handleCheckOut()
    {
        if (!currentDeskId)
            return;

        checkoutError = null;
        isCheckingOut = true;

        try{
            const response = await fetch(
                `/api/desk/${encodeURIComponent(currentDeskId)}/checkout`,
                {
                    method: 'POST',
                    credentials: 'include'
                }
            );

            if (!response.ok) {
                throw new Error('Checkout failed');
            }

            const success = await response.json();

            if (success !== true) {
                throw new Error('Checkout rejected');
            }

            await loadDeskData();
        }
        catch {
            checkoutError = 'Could not get checkout details.';
        }
        finally{
            isCheckingOut = false;
        }
    }
</script>

<main class="space-y-6 p-4 md:mx-16">
    <h1 class="text-3xl font-semibold tracking-tight">Desk check in/out</h1>

    {#if isLoading}
        <p>Loading desk information...</p>
    {:else if loadError}
        <p role="alert">{loadError}</p>
    {/if}

    <h2 class="text-lg font-semibold">Current desk</h2>
    {#if currentDeskId}
        <p>{currentDesk?.name ?? currentDeskId}</p>
        <Button type="button" onclick={handleCheckOut} disabled={isCheckingOut || isLoading}>
            {isCheckingOut ? 'Checking out…' : 'Check out'}
        </Button>
        {#if checkoutError}
            <p role="alert">{checkoutError}</p>
        {/if}
    {:else}
        <p>No desk assigned.</p>
    {/if}
    <h2 class="text-lg font-semibold">Desk availability</h2>
    <ul>
        {#each deskArray as desk (desk.id)}
            <li class="flex items-center justify-between gap-4 border-b py-3">
                <p>{desk.name}</p>
                {#if desk.id === currentDeskId}
                    <p>Your desk</p>
                {:else if desk.occupied}
                    <p>Occupied</p>
                {:else}
                    <p>Available</p>
                {/if}
            </li>
        {/each}
    </ul>
    <Button type="button" onclick={loadDeskData} disabled={isLoading || isCheckingOut}>
        Refresh
    </Button>
</main>