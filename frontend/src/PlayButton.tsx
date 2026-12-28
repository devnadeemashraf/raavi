import { ActionIcon, type ActionIconProps } from '@mantine/core';
import { IconPlayerPauseFilled, IconPlayerPlayFilled } from '@tabler/icons-react';
import { usePlayer } from './hooks';

interface Props extends ActionIconProps {
  url: string;
  label: string;
}

export function PlayButton({ url, label, ...props }: Props) {
  const { playing, toggle } = usePlayer(url);
  const Icon = playing ? IconPlayerPauseFilled : IconPlayerPlayFilled;
  return (
    <ActionIcon
      variant="light"
      size="lg"
      {...props}
      onClick={toggle}
      aria-label={`${playing ? 'Pause' : 'Play'} ${label}`}
    >
      <Icon size={16} />
    </ActionIcon>
  );
}
