<script lang="ts">
	import { getLatestRealtimeDeskData } from '#lib/api/desk_data_ingestion.ts';
	import { checkOut, getUserSession, type DeskSession } from '#lib/api/desk_sessions.ts';
	import { getDesk, type Desk } from '#lib/api/desks.ts';
	import HealthTimerCard from '#lib/ui/user/dashboard/health_timer/HealthTimerCard.svelte';
	import HeightControlCard from '#lib/ui/user/dashboard/height_control/HeightControlCard.svelte';
	import MiniMapCard from '#lib/ui/user/dashboard/mini_map/MiniMapCard.svelte';
	import MySessionCard from '#lib/ui/user/dashboard/my_session/MySessionCard.svelte';
	import { toast } from 'svelte-sonner';
	import type { PageProps } from '../../../$types';

	let { data }: PageProps = $props();

	let isCheckedIn = $state(false);
	let deskSession: DeskSession | null = $state(null);
	let desk: Desk | null = $state(null);
	let currentHeight = $state(0);
	let ws: WebSocket | null = $state(null);

	$effect(async () => {
		await updateDeskSession();

		ws = new WebSocket('ws://localhost:8080/ws');
		ws.onmessage = function (event) {
			console.log('onmessage', event);
			const msg = JSON.parse(event.data);
			if (msg.ty === 'desk_height_changed') {
				const deskHeightMm = msg.new_desk_height_mm;
				currentHeight = deskHeightMm / 10;
			}
			if (msg.ty === 'notification') {
				console.log('notification', msg);
				toast(msg.body.message);
			}
		};
	});

	async function updateDeskSession(fetchDeskSession = true) {
		if (fetchDeskSession) {
			console.log('data', data);
			const userId = data.user.id;
			deskSession = await getUserSession(userId);
		}

		console.log('deskSession', deskSession);
		isCheckedIn = deskSession !== null;
		if (deskSession?.id == null) {
			desk = null;
			return;
		}
		desk = await getDesk(deskSession!.desk_id);
		console.log('desk', desk);

		const realtimeDeskData = await getLatestRealtimeDeskData(desk.id);
		currentHeight = realtimeDeskData.desk_height_mm / 10;
	}

	async function requestCheckOut() {
		await checkOut(deskSession!.id);
		await updateDeskSession();
	}

	function sendMessage(text: string) {
		ws!.send(text);
	}

	async function onNewDeskSession(newDeskSession: DeskSession) {
		console.log('onNewDeskSession', newDeskSession);
		await updateDeskSession(newDeskSession);
	}
</script>

<div
	class="grid h-full grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-[1.5fr_1.5fr_2fr] lg:grid-rows-[auto_1fr]"
>
	<div>
		<MySessionCard {isCheckedIn} {desk} {deskSession} {requestCheckOut} {onNewDeskSession} />
	</div>
	<div><HealthTimerCard {isCheckedIn} /></div>
	<div class="md:col-span-2 lg:col-span-1 lg:row-span-2">
		<HeightControlCard {isCheckedIn} {desk} {currentHeight} />
	</div>
	<div class="md:col-span-2"><MiniMapCard /></div>
</div>
