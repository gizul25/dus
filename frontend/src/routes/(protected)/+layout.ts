import type { LayoutServerLoad } from './$types';
import { goto } from '$app/navigation';

export const ssr = false;

export const load: LayoutServerLoad = async ({ fetch }) => {
    const response = await fetch('/api/user/me', { credentials: 'include' });

    console.log('response', response);
    if (response.status === 401) {
        await goto('/login');
    }

    if (!response.ok) {
        console.error('Could not verify authentication');
        await goto('/login');
    }

    const user = await response.json()
    return { user };
};