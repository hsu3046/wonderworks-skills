// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 AIB Inc. (https://www.aib.vote)
import { useId, useState } from 'react';
import './layered-layout.css';

export function MediaFrame({ src, alt }: { src: string; alt: string }) {
  const id = 'iw-frame-' + useId().replace(/:/g, '');
  const [failedSource, setFailedSource] = useState<string | null>(null);
  const failed = failedSource === src;
  return <div className="iw-media-frame">
    <svg width="0" height="0" className="iw-frame-defs" aria-hidden="true" focusable="false">
      <defs><clipPath id={id} clipPathUnits="objectBoundingBox">
        <path d="M .08 .02 Q .5 -.01 .92 .02 Q .98 .02 .98 .1 L 1 .88 Q 1 .98 .9 .98 L .1 1 Q .02 1 .02 .9 L 0 .12 Q 0 .02 .08 .02 Z" />
      </clipPath></defs>
    </svg>
    <div className="iw-media-mask" style={{ clipPath: `url(#${id})` }}>
      {failed ? <p className="iw-media-fallback" role="img" aria-label={alt}>이미지를 표시할 수 없습니다.</p> : <>
        <img src={src} alt="" aria-hidden="true" className="iw-media-blur" />
        <img src={src} alt={alt} className="iw-media-image" onError={() => setFailedSource(src)} />
      </>}
    </div>
  </div>;
}
