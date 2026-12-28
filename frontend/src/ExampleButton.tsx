import { Button } from '@mantine/core';
import { IconEar, IconPlayerPauseFilled } from '@tabler/icons-react';
import { audioUrl, type Style } from './api';
import { usePlayer } from './hooks';

/** Plays how the line sounds in one mood, for the reader to copy. */
export function ExampleButton({ style, disabled }: { style: Style; disabled: boolean }) {
  const { playing, toggle } = usePlayer(audioUrl.example(style));
  return (
    <Button
      variant="subtle"
      size="compact-sm"
      mt={4}
      ml={-8}
      style={{ alignSelf: 'flex-start' }}
      leftSection={playing ? <IconPlayerPauseFilled size={16} /> : <IconEar size={16} />}
      disabled={disabled}
      onClick={toggle}
    >
      {playing ? 'Stop the example' : 'Hear an example'}
    </Button>
  );
}
