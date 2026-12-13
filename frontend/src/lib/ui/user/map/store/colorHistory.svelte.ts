const MAX = 6;
let recent: string[] = $state([]);

export function useColorHistory() {
	return {
		get recent() {
			return recent;
		},
		push(color: string | undefined) {
			if (!color) {
				return;
			}
			const c = color.trim().toLowerCase();
			if (!c) {
				return;
			}
			recent = [c, ...recent.filter((x) => x !== c)].slice(0, MAX);
		}
	};
}