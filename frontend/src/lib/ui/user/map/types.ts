export const GRID_COLS = 48;
export const GRID_ROWS = 30;
export const CELL_SIZE = 25; // px per cell at scale 1
export const STAGE_WIDTH = GRID_COLS * CELL_SIZE;
export const STAGE_HEIGHT = GRID_ROWS * CELL_SIZE;
export const ROTATION_STEP = 22.5;

export type FilterKey =
    | 'occupation' | 'temperature' | 'light' | 'humidity' | 'errors' | 'warnings' | 'usage';

export type EditTool = 'pan' | 'select' | 'paint' | 'erase';

export interface Room {
    id: string;
    name: string;
    cells: string[]; // keys "gx,gy"
}

export interface Desk {
    id: string;
    name: string;
    gx: number; gy: number; gw: number; gh: number;
    rotation: number;
    occupied: boolean;
    temperature: number;
    light: number;
    humidity: number;
    errorsWeek: number;
    warningsWeek: number;
    usageMinutesWeek: number;
}

export interface Floor {
    id: string;
    name: string;
    order: number;
    rooms: Room[];
    desks: Desk[];
}