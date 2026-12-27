// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 AIB Inc. (https://www.aib.vote)
import { useCallback, useEffect, useRef, useState, type RefObject } from 'react';

export type PlaybackStatus = 'idle' | 'starting' | 'playing' | 'paused' | 'ended' | 'blocked' | 'error';
interface PlaybackState { status: PlaybackStatus; message: string }

export function useMediaPlayback(ref: RefObject<HTMLMediaElement | null>, sourceKey: string) {
  const [state, setState] = useState<PlaybackState>({ status: 'idle', message: '' });
  const generation = useRef(0);
  const desired = useRef(false);
  const alive = useRef(false);
  useEffect(() => {
    const media = ref.current;
    if (!media) return;
    alive.current = true;
    desired.current = false;
    generation.current++;
    media.pause();
    setState({ status: 'idle', message: '' });
    const playing = () => {
      if (!desired.current) { media.pause(); return; }
      setState({ status: 'playing', message: '' });
    };
    const paused = () => {
      // Ignore a queued pause event if a newer play request is already playing.
      if (!media.paused) return;
      desired.current = false; generation.current++;
      setState(previous => ['idle', 'blocked', 'error'].includes(previous.status) ? previous : { status: 'paused', message: '' });
    };
    const ended = () => { desired.current = false; generation.current++; setState({ status: 'ended', message: '' }); };
    const failed = () => { desired.current = false; generation.current++; setState({ status: 'error', message: '미디어를 불러오지 못했습니다.' }); };
    media.addEventListener('playing', playing);
    media.addEventListener('pause', paused);
    media.addEventListener('ended', ended);
    media.addEventListener('error', failed);
    return () => {
      alive.current = false; desired.current = false; generation.current++;
      media.removeEventListener('playing', playing); media.removeEventListener('pause', paused);
      media.removeEventListener('ended', ended); media.removeEventListener('error', failed);
      media.pause();
    };
  }, [ref, sourceKey]);

  const play = useCallback(async () => {
    const media = ref.current;
    if (!media || !alive.current) return;
    const request = ++generation.current;
    desired.current = true;
    setState({ status: 'starting', message: '' });
    try {
      await media.play();
      if (!alive.current || request !== generation.current) { if (!desired.current) media.pause(); return; }
      if (!media.paused) setState({ status: 'playing', message: '' });
    } catch (error: unknown) {
      if (!alive.current || request !== generation.current) return;
      desired.current = false;
      const blocked = error instanceof DOMException && error.name === 'NotAllowedError';
      setState({ status: blocked ? 'blocked' : 'error', message: blocked ? '재생이 차단되었습니다. 재생 버튼을 다시 눌러주세요.' : '미디어를 재생하지 못했습니다.' });
    }
  }, [ref]);
  const pause = useCallback(() => {
    generation.current++; desired.current = false; ref.current?.pause();
    if (alive.current) setState({ status: 'paused', message: '' });
  }, [ref]);
  return { ...state, play, pause };
}
