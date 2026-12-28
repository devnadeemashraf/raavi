import { notifications } from '@mantine/notifications';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useEffect, useRef, useState } from 'react';
import { api, isBusy } from './api';

export const useVoices = () => useQuery({ queryKey: ['voices'], queryFn: api.voices });

export const useMoods = () =>
  useQuery({ queryKey: ['moods'], queryFn: api.moods, staleTime: Infinity });

export const useProjects = () => useQuery({ queryKey: ['projects'], queryFn: api.projects });

export const useEpisodes = (projectId: string) =>
  useQuery({
    queryKey: ['episodes', projectId],
    queryFn: () => api.episodes(projectId),
    refetchInterval: (query) => (query.state.data?.some(isBusy) ? 1000 : false),
  });

/** Runs a change, shows any error, and refreshes the lists it touches. */
export function useChange<Input, Output>(
  change: (input: Input) => Promise<Output>,
  ...refresh: string[]
) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: change,
    onSuccess: () =>
      Promise.all(refresh.map((key) => client.invalidateQueries({ queryKey: [key] }))),
    onError: (error) =>
      notifications.show({ color: 'red', title: 'That did not work', message: error.message }),
  });
}

/** Plays one clip at a time across the whole app. */
const player = new Audio();

export function usePlayer(url: string) {
  const [playing, setPlaying] = useState(false);
  const source = useRef(url);
  source.current = url;

  useEffect(() => {
    const update = () =>
      setPlaying(!player.paused && player.src === new URL(source.current, location.href).href);
    const events = ['play', 'pause', 'ended', 'emptied'];
    events.forEach((name) => player.addEventListener(name, update));
    return () => events.forEach((name) => player.removeEventListener(name, update));
  }, []);

  const toggle = () => {
    if (playing) return player.pause();
    player.src = url;
    player.play().catch(() => setPlaying(false));
  };
  return { playing, toggle };
}

export function useRecorder(onDone: (file: File) => void) {
  const [recorder, setRecorder] = useState<MediaRecorder | null>(null);

  useEffect(
    () => () => {
      if (!recorder) return;
      recorder.onstop = null; // Closing the window throws an unfinished recording away.
      recorder.stream.getTracks().forEach((track) => track.stop());
    },
    [recorder],
  );

  /** Returns whether the microphone could be opened. */
  const start = async () => {
    player.pause(); // Or the microphone records the example as well.
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        // Browser clean-up made for calls changes how a voice sounds.
        audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false },
      });
      const next = new MediaRecorder(stream);
      const chunks: Blob[] = [];
      next.ondataavailable = (event) => chunks.push(event.data);
      next.onstop = () => {
        const time = new Date().toLocaleTimeString();
        onDone(new File(chunks, `Recording ${time}.webm`, { type: next.mimeType }));
        setRecorder(null);
      };
      next.start();
      setRecorder(next);
      return true;
    } catch {
      notifications.show({ color: 'red', message: 'The microphone could not be opened.' });
      return false;
    }
  };
  return { recording: recorder !== null, start, stop: () => recorder?.stop() };
}
