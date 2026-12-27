// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 AIB Inc. (https://www.aib.vote)
import { useEffect, useId, useRef, type ReactNode } from 'react';
import './dialog.css';

interface DialogProps {
  open: boolean;
  title: string;
  onRequestClose: () => void;
  children: ReactNode;
  closeLabel?: string;
}

// This small example supports one open dialog. Use a shared manager for stacks.
export function Dialog({ open, title, onRequestClose, children, closeLabel = '닫기' }: DialogProps) {
  const ref = useRef<HTMLDialogElement>(null);
  const closeButton = useRef<HTMLButtonElement>(null);
  const titleId = useId();
  const current = useRef({ open, onRequestClose });
  current.current = { open, onRequestClose };
  useEffect(() => {
    const dialog = ref.current;
    if (!dialog || !open) return;
    const trigger = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    const x = window.scrollX, y = window.scrollY;
    const properties = ['position', 'top', 'left', 'width', 'padding-right'] as const;
    const body = document.body;
    const saved = properties.map(name => [name, body.style.getPropertyValue(name), body.style.getPropertyPriority(name)] as const);
    const gap = window.innerWidth - document.documentElement.clientWidth;
    const padding = parseFloat(getComputedStyle(body).paddingRight) || 0;
    dialog.showModal();
    body.style.setProperty('position', 'fixed');
    body.style.setProperty('top', `${-y}px`);
    body.style.setProperty('left', `${-x}px`);
    body.style.setProperty('width', '100%');
    body.style.setProperty('padding-right', `${padding + gap}px`);
    closeButton.current?.focus({ preventScroll: true });
    return () => {
      if (dialog.open) dialog.close();
      for (const [name, value, priority] of saved) {
        if (value) body.style.setProperty(name, value, priority);
        else body.style.removeProperty(name);
      }
      window.scrollTo({ left: x, top: y, behavior: 'instant' });
      if (trigger?.isConnected) trigger.focus({ preventScroll: true });
    };
  }, [open]);

  return <dialog ref={ref} className="iw-dialog" aria-labelledby={titleId}
    onCancel={event => { event.preventDefault(); current.current.onRequestClose(); }}
    onClose={() => { if (current.current.open && !ref.current?.open) current.current.onRequestClose(); }}>
    <div className="iw-dialog-backdrop" aria-hidden="true" onClick={() => onRequestClose()} />
    <section className="iw-dialog-panel">
      <header className="iw-dialog-header"><h2 id={titleId}>{title}</h2>
        <button ref={closeButton} type="button" onClick={() => onRequestClose()}>{closeLabel}</button>
      </header>
      <div className="iw-dialog-content">{children}</div>
    </section>
  </dialog>;
}
