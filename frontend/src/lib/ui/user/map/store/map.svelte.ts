import type { Floor, Desk, Room } from '../types';
import { CELL_SIZE } from '../constants';
import { mapApi } from './api';
import { viewStore } from './view.svelte';

function clone<T>(x: T): T {
	return JSON.parse(JSON.stringify(x));
}

const SAVE_DEBOUNCE_MS = 800;

class MapStore {
	floors = $state<Floor[]>([]);
	currentFloorId = $state<string>('');
	history = $state<Floor[][]>([]);
	future = $state<Floor[][]>([]);

	loading = $state(false);
	error = $state('');
	dirty = $state(false);
	saving = $state(false);
	saveError = $state('');

	private viewportCenter = { px: 0, py: 0 };
	private saveTimer: ReturnType<typeof setTimeout> | null = null;
	private lastSavedSnapshot = '';
	private loadingInFlight = false;

	currentFloor = $derived(this.floors.find((f: { id: any; }) => f.id === this.currentFloorId) ?? null);
	visibleFloors = $derived(this.floors.slice().sort((a: { order: number; }, b: { order: number; }) => a.order - b.order));
	floorIndex = $derived(this.visibleFloors.findIndex((f: { id: any; }) => f.id === this.currentFloorId));
	canUndo = $derived(this.history.length > 0);
	canRedo = $derived(this.future.length > 0);

	async load(): Promise<void> {
		if (this.loadingInFlight) {
			return;
		}
		if (this.dirty) {
			return; 
		}
		this.loadingInFlight = true;
		this.loading = true;
		this.error = '';
		try {
			const floors = await mapApi.getMap();
			this.floors = floors;
			this.lastSavedSnapshot = JSON.stringify(floors);
			if (!this.currentFloorId || !floors.some((f) => f.id === this.currentFloorId)) {
				this.currentFloorId = floors[0]?.id ?? '';
			}
		} catch (e) {
			this.error = e instanceof Error ? e.message : 'Failed to load map';
		} finally {
			this.loading = false;
			this.loadingInFlight = false;
		}
	}

	private scheduleSave(): void {
		if (this.saveTimer) {
			clearTimeout(this.saveTimer);
		}
		this.saveTimer = setTimeout(() => this.flushSave(), SAVE_DEBOUNCE_MS);
	}

	async flushSave(): Promise<void> {
		if (this.saveTimer) {
			clearTimeout(this.saveTimer);
			this.saveTimer = null;
		}
		if (!this.dirty) {
			return;
		}

		const snapshot = JSON.stringify(this.floors);
		if (snapshot === this.lastSavedSnapshot) {
			this.dirty = false;
			return;
		}

		this.saving = true;
		this.saveError = '';
		try {
			await mapApi.saveLayout(this.floors);
			this.lastSavedSnapshot = snapshot;
			this.dirty = false;
		} catch (e) {
			this.saveError = e instanceof Error ? e.message : 'Save failed';
		} finally {
			this.saving = false;
		}
	}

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
		this.dirty = true;
		this.scheduleSave();
	}

	private updateFloor(fn: (f: Floor) => Floor): void {
		this.floors = this.floors.map((f: Floor) => (f.id === this.currentFloorId ? fn(f) : f));
	}

	undo(): void {
		if (this.history.length === 0) {
			return;
		}
		this.future.push(clone(this.floors));
		this.floors = this.history.pop()!;
		viewStore.clear();
		viewStore.closeFloorPopup();
		this.dirty = true;
		this.scheduleSave();
	}

	redo(): void {
		if (this.future.length === 0) {
			return;
		}
		this.history.push(clone(this.floors));
		this.floors = this.future.pop()!;
		viewStore.clear();
		viewStore.closeFloorPopup();
		this.dirty = true;
		this.scheduleSave();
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
		this.floors = this.floors.map((f: { id: string; }) => (f.id === id ? { ...f, name: name.trim() } : f));
	}

	resetFloor(id: string): void {
		this.record();
		this.floors = this.floors.map((f: { id: string; }) =>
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
		this.floors = this.floors.filter((f: { id: string; }) => f.id !== id);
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
		const n = this.floors.flatMap((f: { desks: any; }) => f.desks).length + 1;
		const id = `desk-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
		const d: Desk = {
			id,
			name: `D-${String(n).padStart(2, '0')}`,
			px,
			py,
			pw: 4 * CELL_SIZE,
			ph: 2 * CELL_SIZE,
			rotation: 0,
			online: true,
			occupied: false,
			occupied_by_user_id: null,
			occupied_by_user_name: null,
			occupied_since: null,
			temperature: 0,
			light: 0,
			humidity: 0,
			errorsWeek: 0,
			warningsWeek: 0,
			usageMinutesWeek: 0,
			chairs: { n: 1, e: 0, s: 1, w: 0 }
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

		const startRoom = floor.rooms.find((r: { cells: string | string[]; }) => r.cells.includes(cells[0]));
		const targetId = startRoom?.id ?? viewStore.selectedRoomId;
		const targetRoom = targetId ? floor.rooms.find((r: { id: any; }) => r.id === targetId) : null;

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
		if (
			viewStore.selectedRoomId &&
			!this.currentFloor?.rooms.some((r: { id: any; }) => r.id === viewStore.selectedRoomId)
		) {
			viewStore.selectedRoomId = null;
		}
	}
}

export const mapStore = new MapStore();