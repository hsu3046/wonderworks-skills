// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 AIB Inc. (https://www.aib.vote)
export interface GallerySnapshot {
  readonly ids: readonly string[];
  readonly selectedId: string | null;
}

export function wrapIndex(index: number, count: number): number {
  if (!Number.isInteger(index) || !Number.isInteger(count) || count < 0) {
    throw new RangeError('Index and count must be integers; count cannot be negative.');
  }
  return count === 0 ? -1 : ((index % count) + count) % count;
}

export function createGallery(initialIds: readonly string[], initialId?: string) {
  const listeners = new Set<() => void>();
  const checked = (ids: readonly string[]) => {
    if (ids.some(id => !id) || new Set(ids).size !== ids.length) throw new Error('Gallery IDs must be unique and nonempty.');
    return Object.freeze([...ids]);
  };
  const ids = checked(initialIds);
  let snapshot: GallerySnapshot = Object.freeze({ ids, selectedId: initialId && ids.includes(initialId) ? initialId : ids[0] ?? null });
  const publish = (next: GallerySnapshot) => {
    snapshot = Object.freeze(next);
    for (const listener of listeners) listener();
  };
  const select = (id: string) => {
    if (!snapshot.ids.includes(id)) throw new RangeError(`Unknown gallery ID: ${id}`);
    if (snapshot.selectedId !== id) publish({ ...snapshot, selectedId: id });
  };
  return {
    getSnapshot: () => snapshot,
    subscribe: (listener: () => void) => { listeners.add(listener); return () => { listeners.delete(listener); }; },
    select,
    step: (delta: number) => {
      const index = wrapIndex(snapshot.ids.indexOf(snapshot.selectedId ?? '') + delta, snapshot.ids.length);
      if (index >= 0) select(snapshot.ids[index]);
    },
    setItems: (nextIds: readonly string[]) => {
      const next = checked(nextIds);
      const selectedId = snapshot.selectedId && next.includes(snapshot.selectedId) ? snapshot.selectedId : next[0] ?? null;
      if (selectedId !== snapshot.selectedId || next.length !== snapshot.ids.length || next.some((id, i) => id !== snapshot.ids[i])) {
        publish({ ids: next, selectedId });
      }
    },
  };
}

// Native horizontal LTR rail. Physical infinite looping is a separate view concern.
export function centerRailItem(viewport: HTMLElement, item: HTMLElement, behavior: ScrollBehavior = 'smooth'): void {
  if (!viewport.contains(item)) throw new Error('The selected item must belong to the rail.');
  const bounds = item.getBoundingClientRect();
  const viewportLeft = viewport.getBoundingClientRect().left + viewport.clientLeft;
  const center = viewport.scrollLeft + bounds.left - viewportLeft + bounds.width / 2;
  viewport.scrollTo({ left: center - viewport.clientWidth / 2,
    behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : behavior });
}
