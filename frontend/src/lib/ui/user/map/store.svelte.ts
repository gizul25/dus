import type { EditTool, FilterKey, Floor, Desk, Room } from './types';
import { GRID_COLS, GRID_ROWS } from './types';
import { createMockFloors } from './data';

class MapStore {
    floors = $state<Floor[]>(createMockFloors());
    currentFloorId = $state<string>(this.floors[0]?.id ?? '');
    filter = $state<FilterKey>('occupation');
    tool = $state<EditTool>('pan');
    selectedDeskId = $state<string | null>(null);
    selectedRoomId = $state<string | null>(null);

    currentFloor = $derived(this.floors.find((f) => f.id === this.currentFloorId) ?? null);
    visibleFloors = $derived(this.floors.slice().sort((a, b) => a.order - b.order));
    floorIndex = $derived(this.visibleFloors.findIndex((f) => f.id === this.currentFloorId));

    setFloor(id: string) {
        if (this.currentFloorId === id) return;
        this.currentFloorId = id;
        this.selectedDeskId = null;
        this.selectedRoomId = null;
    }
    stepFloor(delta: number) {
        const list = this.visibleFloors;
        if (list.length < 2) return;
        const next = (this.floorIndex + delta + list.length) % list.length;
        this.setFloor(list[next].id);
    }

    addFloor() {
        const n = this.floors.length + 1;
        const id = `floor-${n}`;
        this.floors = [...this.floors, { id, name: `Floor ${n}`, order: n - 1, rooms: [], desks: [] }];
        this.setFloor(id);
    }
    removeFloor(id: string) {
        if (this.floors.length <= 1) return;
        const was = this.currentFloorId === id;
        this.floors = this.floors.filter((f) => f.id !== id);
        if (was && this.floors[0]) this.setFloor(this.floors[0].id);
    }

    private updateFloor(fn: (f: Floor) => Floor) {
        this.floors = this.floors.map((f) => (f.id === this.currentFloorId ? fn(f) : f));
    }

    addDesk() {
        const n = this.floors.flatMap((f) => f.desks).length + 1;
        const id = `D-${String(n).padStart(2, '0')}`;
        const gx = Math.floor(GRID_COLS / 2) - 2;
        const gy = Math.floor(GRID_ROWS / 2) - 2;
        const d: Desk = {
            id, name: id, gx, gy, gw: 4, gh: 4, rotation: 0,
            occupied: false, temperature: 21, light: 0.5, humidity: 45,
            errorsWeek: 0, warningsWeek: 0, usageMinutesWeek: 0
        };
        this.updateFloor((f) => ({ ...f, desks: [...f.desks, d] }));
        this.selectedDeskId = id;
        this.selectedRoomId = null;
    }
    updateDesk(id: string, patch: Partial<Desk>) {
        this.updateFloor((f) => ({ ...f, desks: f.desks.map((d) => (d.id === id ? { ...d, ...patch } : d)) }));
    }
    removeDesk(id: string) {
        this.updateFloor((f) => ({ ...f, desks: f.desks.filter((d) => d.id !== id) }));
        if (this.selectedDeskId === id) this.selectedDeskId = null;
    }

    renameRoom(id: string, name: string) {
        this.updateFloor((f) => ({ ...f, rooms: f.rooms.map((r) => (r.id === id ? { ...r, name } : r)) }));
    }
    removeRoom(id: string) {
        this.updateFloor((f) => ({ ...f, rooms: f.rooms.filter((r) => r.id !== id) }));
        if (this.selectedRoomId === id) this.selectedRoomId = null;
    }

    /** Paint cells. If a room is selected, add to it. Otherwise create a new room per stroke. */
    paintCells(cells: string[]) {
        if (cells.length === 0) return;
        if (this.selectedRoomId) {
            const rid = this.selectedRoomId;
            this.updateFloor((f) => ({
                ...f,
                rooms: f.rooms.map((r) => (r.id === rid ? { ...r, cells: mergeCells(r.cells, cells) } : r)),
                // remove these cells from other rooms
                // (a cell belongs to one room — later paint wins)
            }));
            this.updateFloor((f) => ({
                ...f,
                rooms: f.rooms.map((r) =>
                    r.id !== rid ? { ...r, cells: r.cells.filter((c) => !cells.includes(c)) } : r
                )
            }));
        } else {
            const roomId = `room-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
            const n = this.currentFloor ? this.currentFloor.rooms.length + 1 : 1;
            const room: Room = { id: roomId, name: `Room ${n}`, cells: [...new Set(cells)] };
            this.updateFloor((f) => ({
                ...f,
                rooms: [
                    ...f.rooms.map((r) => ({ ...r, cells: r.cells.filter((c) => !cells.includes(c)) })),
                    room
                ]
            }));
            this.selectedRoomId = roomId;
        }
    }

    eraseCells(cells: string[]) {
        if (cells.length === 0) return;
        this.updateFloor((f) => ({
            ...f,
            rooms: f.rooms
                .map((r) => ({ ...r, cells: r.cells.filter((c) => !cells.includes(c)) }))
                .filter((r) => r.cells.length > 0)
        }));
        if (this.selectedRoomId && !this.currentFloor?.rooms.some((r) => r.id === this.selectedRoomId)) {
            this.selectedRoomId = null;
        }
    }

    roomAtCell(cellKey: string): Room | null {
        return this.currentFloor?.rooms.find((r) => r.cells.includes(cellKey)) ?? null;
    }

    selectDesk(id: string) { this.selectedDeskId = this.selectedDeskId === id ? null : id; this.selectedRoomId = null; }
    selectRoom(id: string) { this.selectedRoomId = this.selectedRoomId === id ? null : id; this.selectedDeskId = null; }
    clearSelection() { this.selectedDeskId = null; this.selectedRoomId = null; }
}

function mergeCells(a: string[], b: string[]): string[] {
    return [...new Set([...a, ...b])];
}

export const mapStore = new MapStore();