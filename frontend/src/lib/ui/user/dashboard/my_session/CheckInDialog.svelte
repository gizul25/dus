<script lang="ts">
	import * as Dialog from '#lib/components/ui/dialog/index.js';
	import * as Field from '#lib/components/ui/field/index.js';
	import { Button, buttonVariants } from '#lib/components/ui/button/index.js';
	import { Input } from '#lib/components/ui/input/index.js';
	import { Label } from '#lib/components/ui/label/index.js';


    let { open = $bindable(), isCheckedIn = $bindable(), } = $props();
	async function checkIn() {
        isCheckedIn = true;
        open = false;
	}
</script>

<Dialog.Root bind:open>
	<form>
		<Dialog.Content class="sm:max-w-sm">
			<Dialog.Header>
				<Dialog.Title>Avaliable desks</Dialog.Title>
			</Dialog.Header>
			<Field.Group>
				// 
			</Field.Group>
			<Dialog.Footer>
				<Dialog.Close type="button" class={buttonVariants({ variant: 'outline' })}>
					Cancel
				</Dialog.Close>
				<Button type="submit" onclick={checkIn}>Check in</Button>
			</Dialog.Footer>
		</Dialog.Content>
	</form>
</Dialog.Root>
