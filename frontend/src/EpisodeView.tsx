import {
  ActionIcon,
  Alert,
  Badge,
  Button,
  Card,
  Group,
  Loader,
  Menu,
  Progress,
  Stack,
  Switch,
  Text,
  Textarea,
  Title,
  Tooltip,
} from '@mantine/core';
import {
  IconArrowsExchange,
  IconDots,
  IconDownload,
  IconFolderOpen,
  IconPlayerStop,
  IconRefresh,
  IconTrash,
} from '@tabler/icons-react';
import { useState } from 'react';
import { api, audioUrl, isBusy, type Episode } from './api';
import { useChange, useMoods } from './hooks';
import { PlayButton } from './PlayButton';

const CLEAR = 0.9;
const STAGES = {
  '': 'Waiting for its turn',
  voice: 'Recording the voice',
  sounds: 'Finding the sound effects',
  mix: 'Mixing',
};

export function EpisodeView({ episode, onDeleted }: { episode: Episode; onDeleted: () => void }) {
  const busy = isBusy(episode);
  const cancel = useChange(api.cancelEpisode, 'episodes');
  const remove = useChange(api.deleteEpisode, 'episodes');
  const mix = useChange(api.mixAgain, 'episodes');
  const open = useChange(api.openFolder);

  return (
    <Stack>
      <Group justify="space-between" wrap="nowrap" align="flex-start">
        <Title order={2} size="h3">
          {episode.title}
        </Title>
        {!busy && (
          <Menu position="bottom-end">
            <Menu.Target>
              <ActionIcon variant="subtle" color="gray" aria-label="Episode options">
                <IconDots size={18} />
              </ActionIcon>
            </Menu.Target>
            <Menu.Dropdown>
              <Menu.Item
                color="red"
                leftSection={<IconTrash size={16} />}
                onClick={() =>
                  confirm('Delete this episode?') &&
                  remove.mutate(episode.id, { onSuccess: onDeleted })
                }
              >
                Delete episode
              </Menu.Item>
            </Menu.Dropdown>
          </Menu>
        )}
      </Group>

      {episode.error && <Alert color="red">{episode.error}</Alert>}

      {busy ? (
        <Group wrap="nowrap">
          <Stack flex={1} gap={6}>
            <Text size="sm">{STAGES[episode.stage]}</Text>
            <Progress value={episode.progress * 100} animated aria-label={STAGES[episode.stage]} />
          </Stack>
          <Button
            variant="default"
            leftSection={<IconPlayerStop size={18} />}
            onClick={() => cancel.mutate(episode.id)}
          >
            Stop
          </Button>
        </Group>
      ) : (
        <>
          {episode.version > 0 && (
            <audio controls src={audioUrl.episode(episode)} style={{ width: '100%' }} />
          )}
          <Group>
            {episode.version > 0 && (
              <Button
                component="a"
                href={audioUrl.episode(episode)}
                download={`${episode.title}.wav`}
                leftSection={<IconDownload size={18} />}
              >
                Download
              </Button>
            )}
            <Button
              variant="default"
              leftSection={<IconFolderOpen size={18} />}
              onClick={() => open.mutate(episode.id)}
            >
              Open folder
            </Button>
            <Tooltip label="Use the sounds and background chosen now">
              <Button
                variant="default"
                leftSection={<IconRefresh size={18} />}
                loading={mix.isPending}
                onClick={() => mix.mutate(episode.id)}
              >
                {episode.version ? 'Mix again' : 'Continue'}
              </Button>
            </Tooltip>
            {episode.seconds > 0 && (
              <Text size="sm" c="dimmed">
                {episode.seconds.toFixed(1)} seconds
              </Text>
            )}
          </Group>
        </>
      )}

      {episode.lines.map((_, index) => (
        <LineCard key={index} episode={episode} index={index} />
      ))}
    </Stack>
  );
}

function LineCard({ episode, index }: { episode: Episode; index: number }) {
  const line = episode.lines[index];
  const [text, setText] = useState(line.text);
  const { data: moods } = useMoods();
  const record = useChange(() => api.recordLine(episode.id, index, text), 'episodes');

  return (
    <Card withBorder padding="sm">
      <Group align="flex-start" wrap="nowrap">
        {line.status === 'running' ? (
          <Loader size={34} />
        ) : (
          <PlayButton
            url={audioUrl.line(episode, index)}
            label={`line ${index + 1}`}
            disabled={!line.version}
          />
        )}
        <Stack flex={1} gap={6}>
          <Textarea
            aria-label={`Line ${index + 1}`}
            variant="unstyled"
            autosize
            dir="auto"
            classNames={{ input: 'script' }}
            value={text}
            onChange={(event) => setText(event.currentTarget.value)}
          />
          <Group gap="xs">
            {line.status === 'running' && <Text size="sm">Take {line.takes}</Text>}
            {line.style !== 'main' && (
              <Badge variant="outline" color="gray">
                {moods?.moods.find(({ style }) => style === line.style)?.label}
              </Badge>
            )}
            {line.pronunciation !== null && (
              <Tooltip label={`Heard: ${line.heard}`} multiline maw={420}>
                <Badge
                  variant="light"
                  tabIndex={0}
                  color={line.pronunciation >= CLEAR ? 'teal' : 'orange'}
                >
                  Clear {Math.round(line.pronunciation * 100)}%
                </Badge>
              </Tooltip>
            )}
            {line.similarity !== null && (
              <Badge variant="light" color="gray">
                Voice match {Math.round(line.similarity * 100)}%
              </Badge>
            )}
            {line.weak_words.length > 0 && (
              <Text size="sm">
                Check: <bdi>{line.weak_words.join('، ')}</bdi>
              </Text>
            )}
          </Group>
          {line.effects.map((_, number) => (
            <EffectRow key={number} episode={episode} index={index} number={number} />
          ))}
        </Stack>
        <Tooltip label="Record this line again">
          <ActionIcon
            variant="default"
            size="lg"
            aria-label={`Record line ${index + 1} again`}
            disabled={isBusy(episode) || !text.trim()}
            loading={record.isPending}
            onClick={() => record.mutate(undefined)}
          >
            <IconRefresh size={18} />
          </ActionIcon>
        </Tooltip>
      </Group>
    </Card>
  );
}

interface EffectProps {
  episode: Episode;
  index: number;
  number: number;
}

function EffectRow({ episode, index, number }: EffectProps) {
  const effect = episode.lines[index].effects[number];
  const { options, titles, chosen, enabled, description } = effect;
  const change = useChange(
    (next: { chosen: number; enabled: boolean }) =>
      api.changeEffect(episode.id, index, number, next.chosen, next.enabled),
    'episodes',
  );
  const locked = isBusy(episode) || change.isPending;

  return (
    <Group gap="xs" wrap="nowrap">
      <PlayButton
        size="sm"
        color="gray"
        url={options.length ? audioUrl.sound(options[chosen]) : ''}
        label={description}
        disabled={!options.length}
      />
      <div style={{ flex: 1, minWidth: 0 }}>
        <Text size="sm">{description}</Text>
        <Text size="xs" c="dimmed" truncate>
          {options.length
            ? titles[chosen]
            : episode.version
              ? 'No matching sound without music was found'
              : 'Not chosen yet'}
        </Text>
      </div>
      {options.length > 1 && (
        <Tooltip label={`Try another sound (${chosen + 1} of ${options.length})`}>
          <ActionIcon
            variant="subtle"
            color="gray"
            aria-label={`Try another sound for ${description}`}
            disabled={locked}
            onClick={() => change.mutate({ chosen: (chosen + 1) % options.length, enabled })}
          >
            <IconArrowsExchange size={16} />
          </ActionIcon>
        </Tooltip>
      )}
      {options.length > 0 && (
        <Switch
          size="xs"
          aria-label={`Use ${description}`}
          checked={enabled}
          disabled={locked}
          onChange={(event) => change.mutate({ chosen, enabled: event.currentTarget.checked })}
        />
      )}
    </Group>
  );
}
