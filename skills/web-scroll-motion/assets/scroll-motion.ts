// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 AIB Inc. (https://www.aib.vote)
export interface ProgressOptions {
  root?: HTMLElement | null;
  start?: number;
  end?: number;
  reducedValue?: number;
}

export function observeScrollProgress(
  marker: HTMLElement,
  render: (progress: number) => void,
  { root = null, start = 0.85, end = 0.15, reducedValue = 1 }: ProgressOptions = {},
): { refresh: () => void; destroy: () => void } {
  if (![start, end, reducedValue].every(Number.isFinite) || start <= end || end < 0 || start > 1) {
    throw new RangeError('Progress boundaries must satisfy 0 <= end < start <= 1.');
  }
  const preference = window.matchMedia('(prefers-reduced-motion: reduce)');
  const scroller: Window | HTMLElement = root ?? window;
  let frame = 0;
  let disposed = false;
  const clamp = (value: number) => Math.max(0, Math.min(1, value));
  const update = () => {
    frame = 0;
    if (disposed) return;
    if (preference.matches) { render(clamp(reducedValue)); return; }
    const viewportTop = root ? root.getBoundingClientRect().top + root.clientTop : 0;
    const height = root?.clientHeight ?? window.innerHeight;
    const bounds = marker.getBoundingClientRect();
    const distance = Math.max(1, bounds.height + height * (start - end));
    render(clamp((viewportTop + height * start - bounds.top) / distance));
  };
  const refresh = () => { if (!disposed && !frame) frame = requestAnimationFrame(update); };
  const observer = new ResizeObserver(refresh);
  observer.observe(marker);
  if (root) observer.observe(root);
  scroller.addEventListener('scroll', refresh, { passive: true });
  window.addEventListener('resize', refresh);
  preference.addEventListener('change', refresh);
  void document.fonts?.ready.then(refresh);
  update();
  return {
    refresh,
    destroy: () => {
      if (disposed) return;
      disposed = true;
      cancelAnimationFrame(frame);
      observer.disconnect();
      scroller.removeEventListener('scroll', refresh);
      window.removeEventListener('resize', refresh);
      preference.removeEventListener('change', refresh);
    },
  };
}

export function revealOnEnter(element: HTMLElement, root: HTMLElement | null = null): () => void {
  const preference = window.matchMedia('(prefers-reduced-motion: reduce)');
  let observer: IntersectionObserver | undefined;
  const reveal = () => { element.dataset.revealed = 'true'; observer?.disconnect(); };
  const changed = () => { if (preference.matches) reveal(); };
  if (preference.matches) reveal();
  else {
    element.dataset.revealed = 'false';
    observer = new IntersectionObserver(entries => {
      if (entries.some(entry => entry.isIntersecting)) reveal();
    }, { root, threshold: 0.08 });
    observer.observe(element);
  }
  preference.addEventListener('change', changed);
  return () => { observer?.disconnect(); preference.removeEventListener('change', changed); };
}
