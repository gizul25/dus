import type { EditTool, FilterKey, CellPos } from '../types';

class ViewStore {
	filter = $state<FilterKey>('occupation');
	tool = $state<EditTool>('select');
	selectedDeskId = $state<string | null>(null);
	selectedRoomId = $state<string | null>(null);
	cellPopup = $state<CellPos | null>(null);
	floorPopupOpen = $state(false);
	deskInteracting = $state(false);
	searchQuery = $state('');

	selectDesk(id: string): void {
		this.selectedDeskId = this.selectedDeskId === id ? null : id;
		this.selectedRoomId = null;
		this.cellPopup = null;
	}

	selectRoom(id: string): void {
		this.selectedRoomId = this.selectedRoomId === id ? null : id;
		this.selectedDeskId = null;
		this.cellPopup = null;
	}

	clear(): void {
		this.selectedDeskId = null;
		this.selectedRoomId = null;
		this.cellPopup = null;
	}

	openCellPopup(gx: number, gy: number): void {
		this.cellPopup = { gx, gy };
		this.selectedDeskId = null;
		this.selectedRoomId = null;
	}

	closeCellPopup(): void {
		this.cellPopup = null;
	}

	openFloorPopup(): void {
		this.floorPopupOpen = true;
		this.selectedDeskId = null;
		this.selectedRoomId = null;
		this.cellPopup = null;
	}

	closeFloorPopup(): void {
		this.floorPopupOpen = false;
	}

	setFilter(f: FilterKey): void {
		this.filter = f;
	}

	setTool(t: EditTool): void {
		this.tool = t;
	}

	setSearchQuery(q: string): void {
		this.searchQuery = q;
	}
}

export const viewStore = new ViewStore();