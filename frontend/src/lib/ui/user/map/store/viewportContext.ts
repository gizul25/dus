import { getContext, setContext } from 'svelte';
import type { Bounds } from '../types';

export interface ViewportCtx {
	toStage: (e: PointerEvent | MouseEvent) => { x: number; y: number };
	isPanning: () => boolean;
	scale: () => number;
	panX: () => number;
	panY: () => number;
	visibleBounds: () => Bounds;
	zoomIn: () => void;
	zoomOut: () => void;
	fit: () => void;
}

const KEY = Symbol('map-viewport');

export function setViewportCtx(ctx: ViewportCtx): void {
	setContext(KEY, ctx);
}

export function getViewportCtx(): ViewportCtx | null {
	return getContext(KEY) ?? null;
}