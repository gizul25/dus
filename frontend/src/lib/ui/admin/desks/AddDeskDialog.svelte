<script lang="ts">
	import * as Dialog from '#lib/components/ui/dialog/index.js';
	import * as Field from '#lib/components/ui/field/index.js';
	import { Button, buttonVariants } from '#lib/components/ui/button/index.js';
	import { Input } from '#lib/components/ui/input/index.js';
	import { Label } from '#lib/components/ui/label/index.js';

	let { desk = $bindable(), isOpen = $bindable(), createNewDesk } = $props();

	async function onSubmit() {
		const res = await createNewDesk(desk);
		if (res) {
			isOpen = false;
		}
	}
</script>

<Dialog.Root bind:open={isOpen}>
	<form>
		<Dialog.Content class="sm:max-w-sm">
			<Dialog.Header>
				<Dialog.Title>Add desk</Dialog.Title>
			</Dialog.Header>
			<Field.Group>
				<Field.Field>
					<Label for="name-1">Name</Label>
					<Input id="name-1" name="name" bind:value={desk.name} />
				</Field.Field>
				<Field.Field>
					<Label for="desk-rest-id-1">Desk REST ID</Label>
					<Input id="desk-rest-id-1" name="desk-rest-id" bind:value={desk.desk_rest_id} />
				</Field.Field>
				<Field.Field>
					<Label for="min-height-mm-1">Min height (in mm)</Label>
					<Input id="min-height-mm-1" name="min-height-mm" bind:value={desk.min_height_mm} />
				</Field.Field>
				<Field.Field>
					<Label for="max-height-mm-1">Max height (in mm)</Label>
					<Input id="max-height-mm-1" name="max-height-mm" bind:value={desk.max_height_mm} />
				</Field.Field>
				<Field.Field>
					<Label for="desk-category-id-1">Desk category ID</Label>
					<Input
						id="desk-category-id-1"
						name="desk-category-id"
						bind:value={desk.desk_category_id}
					/>
				</Field.Field>
			</Field.Group>
			<Dialog.Footer>
				<Dialog.Close type="button" class={buttonVariants({ variant: 'outline' })}>
					Cancel
				</Dialog.Close>
				<Button type="submit" onclick={onSubmit}>Create new desk</Button>
			</Dialog.Footer>
		</Dialog.Content>
	</form>
</Dialog.Root>
