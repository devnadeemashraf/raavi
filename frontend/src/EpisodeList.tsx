import { Loader, NavLink, Text } from '@mantine/core';
import { isBusy, type Episode } from './api';

interface Props {
  episodes: Episode[];
  openId: string | null;
  onOpen: (id: string) => void;
}

export function EpisodeList({ episodes, openId, onOpen }: Props) {
  if (!episodes.length) {
    return (
      <Text size="sm" c="dimmed">
        The episodes of this project appear here.
      </Text>
    );
  }
  return episodes.map((episode) => (
    <NavLink
      key={episode.id}
      component="button"
      active={episode.id === openId}
      label={
        <Text size="sm" lineClamp={2}>
          {episode.title}
        </Text>
      }
      description={new Date(episode.created * 1000).toLocaleString([], {
        dateStyle: 'medium',
        timeStyle: 'short',
      })}
      rightSection={isBusy(episode) && <Loader size="xs" />}
      onClick={() => onOpen(episode.id)}
    />
  ));
}
