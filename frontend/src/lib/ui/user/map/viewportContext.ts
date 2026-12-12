import { getContext, setContext } from 'svelte';

export interface ViewportCtx {
    /** Convert a pointer/mouse event into stage coordinates (0..STAGE_WIDTH, 0..STAGE_HEIGHT). */
    toStage: (e: PointerEvent | MouseEvent) => { x: number; y: number };
    /** True while the user is dragging (pan). Edit tools use this to ignore accidental clicks. */
    isPanning: () => boolean;
}

const KEY = Symbol('map-viewport');

export function setViewportCtx(ctx: ViewportCtx) { setContext(KEY, ctx); }
export function getViewportCtx(): ViewportCtx | null { return getContext(KEY) ?? null; }