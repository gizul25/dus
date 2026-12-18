import type { Floor, Desk } from '../types';
import { CELL_SIZE } from '../constants';
import { createMockFloors } from '../data';
import { viewStore } from './view.svelte';

function clone(floors: Floor[]): Floor[] {
	return JSON.parse(JSON.stringify(floors));
}

class MapStore {
	floors = $state<Floor[]>(createMockFloors());
	currentFloorId = $state<string>(this.floors[0]?.id ?? '');
	history = $state<Floor[][]>([]);
	future = $state<Floor[][]>([]);

	private viewportCenter = { px: 0, py: 0 };

	currentFloor = $derived(this.floors.find((f) => f.id === this.currentFloorId) ?? null);
	visibleFloors = $derived(this.floors.slice().sort((a, b) => a.order - b.order));
	floorIndex = $derived(this.visibleFloors.findIndex((f) => f.id === this.currentFloorId));
	canUndo = $derived(this.history.length > 0);
	canRedo = $derived(this.future.length > 0);

	setViewportCenter(px: number, py: number): void {
		this.viewportCenter = { px, py };
	}

	setFloor(id: string): void {
		if (this.currentFloorId === id) {
			return;
		}
		this.currentFloorId = id;
		viewStore.clear();
		viewStore.closeFloorPopup();
	}

	stepFloor(delta: number): void {
		const list = this.visibleFloors;
		if (list.length < 2) {
			return;
		}
		const next = (this.floorIndex + delta + list.length) % list.length;
		this.setFloor(list[next].id);
	}

	private record(): void {
		this.history.push(clone(this.floors));
		this.future = [];
	}

	private updateFloor(fn: (f: Floor) => Floor): void {
		this.floors = this.floors.map((f) => (f.id === this.currentFloorId ? fn(f) : f));
	}

	undo(): void {
		if (this.history.length === 0) {
			return;
		}
		this.future.push(clone(this.floors));
		this.floors = this.history.pop()!;
		viewStore.clear();
		viewStore.closeFloorPopup();
	}

	redo(): void {
		if (this.future.length === 0) {
			return;
		}
		this.history.push(clone(this.floors));
		this.floors = this.future.pop()!;
		viewStore.clear();
		viewStore.closeFloorPopup();
	}

	addFloor(): void {
		this.record();
		const id = `floor-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
		const n = this.floors.length + 1;
		this.floors = [
			...this.floors,
			{ id, name: `Floor ${n}`, order: n - 1, rooms: [], desks: [] }
		];
		this.currentFloorId = id;
		viewStore.clear();
		viewStore.openFloorPopup();
	}

	renameFloor(id: string, name: string): void {
		if (!name.trim()) {
			return;
		}
		this.record();
		this.floors = this.floors.map((f) => (f.id === id ? { ...f, name: name.trim() } : f));
	}

	resetFloor(id: string): void {
		this.record();
		this.floors = this.floors.map((f) =>
			f.id === id ? { ...f, rooms: [], desks: [] } : f
		);
		viewStore.clear();
	}

	removeFloor(id: string): void {
		if (this.floors.length <= 1) {
			return;
		}
		this.record();
		const was = this.currentFloorId === id;
		this.floors = this.floors.filter((f) => f.id !== id);
		if (was && this.floors[0]) {
			this.currentFloorId = this.floors[0].id;
		}
		viewStore.clear();
		viewStore.closeFloorPopup();
	}

	addDesk(): void {
		const pw = 4 * CELL_SIZE;
		const ph = 2 * CELL_SIZE;
		const px = Math.round(this.viewportCenter.px - pw / 2);
		const py = Math.round(this.viewportCenter.py - ph / 2);
		this.insertDesk(px, py);
	}

	addDeskAt(gx: number, gy: number): void {
		this.insertDesk(gx * CELL_SIZE, gy * CELL_SIZE);
	}

	private insertDesk(px: number, py: number): void {
		this.record();
		const n = this.floors.flatMap((f) => f.desks).length + 1;
		const id = `desk-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
		const d: Desk = {
			id,
			name: `D-${String(n).padStart(2, '0')}`,
			px,
			py,
			pw: 4 * CELL_SIZE,
			ph: 2 * CELL_SIZE,
			rotation: 0,
			occupied: false,
			temperature: 21,
			light: 0.5,
			humidity: 45,
			errorsWeek: 0,
			warningsWeek: 0,
			usageMinutesWeek: 0
		};
		this.updateFloor((f) => ({ ...f, desks: [...f.desks, d] }));
		viewStore.selectDesk(id);
		viewStore.setTool('select');
	}

	updateDesk(id: string, patch: Partial<Desk>): void {
		this.record();
		this.updateFloor((f) => ({
			...f,
			desks: f.desks.map((d) => (d.id === id ? { ...d, ...patch } : d))
		}));
	}

	removeDesk(id: string): void {
		this.record();
		this.updateFloor((f) => ({ ...f, desks: f.desks.filter((d) => d.id !== id) }));
		if (viewStore.selectedDeskId === id) {
			viewStore.selectedDeskId = null;
		}
	}

	addRoomAt(gx: number, gy: number): void {
		this.record();
		const n = this.currentFloor ? this.currentFloor.rooms.length + 1 : 1;
		const id = `room-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
		this.updateFloor((f) => ({
			...f,
			rooms: [...f.rooms, { id, name: `Room ${n}`, cells: [`${gx},${gy}`] }]
		}));
		viewStore.selectRoom(id);
		viewStore.setTool('select');
	}

	renameRoom(id: string, name: string): void {
		this.record();
		this.updateFloor((f) => ({
			...f,
			rooms: f.rooms.map((r) => (r.id === id ? { ...r, name } : r))
		}));
	}

	setRoomColor(id: string, color: string | undefined): void {
		this.record();
		this.updateFloor((f) => ({
			...f,
			rooms: f.rooms.map((r) => (r.id === id ? { ...r, color } : r))
		}));
	}

	removeRoom(id: string): void {
		this.record();
		this.updateFloor((f) => ({ ...f, rooms: f.rooms.filter((r) => r.id !== id) }));
		if (viewStore.selectedRoomId === id) {
			viewStore.selectedRoomId = null;
		}
	}

	paintCells(cells: string[]): void {
		if (cells.length === 0) {
			return;
		}

		const floor = this.currentFloor;
		if (!floor) {
			return;
		}
		this.record();

		const startRoom = floor.rooms.find((r) => r.cells.includes(cells[0]));
		const targetId = startRoom?.id ?? viewStore.selectedRoomId;
		const targetRoom = targetId ? floor.rooms.find((r) => r.id === targetId) : null;

		if (targetRoom) {
			const rid = targetRoom.id;
			this.updateFloor((f) => ({
				...f,
				rooms: f.rooms.map((r) => {
					if (r.id === rid) {
						return { ...r, cells: [...new Set([...r.cells, ...cells])] };
					}
					return { ...r, cells: r.cells.filter((c) => !cells.includes(c)) };
				})
			}));
			viewStore.selectedRoomId = rid;
		} else {
			const id = `room-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
			const n = floor.rooms.length + 1;
			this.updateFloor((f) => ({
				...f,
				rooms: [
					...f.rooms.map((r) => ({ ...r, cells: r.cells.filter((c) => !cells.includes(c)) })),
					{ id, name: `Room ${n}`, cells: [...new Set(cells)] }
				]
			}));
			viewStore.selectedRoomId = id;
		}
	}

	eraseCells(cells: string[]): void {
		if (cells.length === 0) {
			return;
		}

		this.record();
		this.updateFloor((f) => ({
			...f,
			rooms: f.rooms
				.map((r) => ({ ...r, cells: r.cells.filter((c) => !cells.includes(c)) }))
				.filter((r) => r.cells.length > 0)
		}));
		if (viewStore.selectedRoomId &&
			!this.currentFloor?.rooms.some((r) => r.id === viewStore.selectedRoomId)
		) {
			viewStore.selectedRoomId = null;
		}
	}
}

export const mapStore = new MapStore();