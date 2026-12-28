import {
  Button,
  FileButton,
  Group,
  NumberInput,
  SegmentedControl,
  Select,
  Stack,
  Text,
  Textarea,
} from '@mantine/core';
import { useDebouncedValue, useLocalStorage } from '@mantine/hooks';
import { keepPreviousData, useQuery } from '@tanstack/react-query';
import { api, type BedChoice, type Project, type Quality } from './api';
import { useChange, useVoices } from './hooks';
import { VoicePicker } from './VoicePicker';

interface Props {
  project: Project;
  onCreated: (id: string) => void;
}

export function Composer({ project, onCreated }: Props) {
  const [script, setScript] = useLocalStorage({
    key: `script-${project.id}`,
    defaultValue: '',
    serialize: (value) => value,
    deserialize: (value) => value ?? '',
  });
  const { data: voices = [] } = useVoices();
  const change = useChange(api.changeProject, 'projects');
  const uploadBed = useChange((file: File) => api.uploadBed(project.id, file), 'projects');
  const create = useChange(() => api.addEpisode(project.id, script), 'episodes');
  const update = (part: Partial<Project>) => change.mutate({ ...project, ...part });
  const hasVoice = voices.some(({ id }) => id === project.voice_id);

  return (
    <Stack gap="lg">
      <VoicePicker value={project.voice_id} onChange={(voice_id) => update({ voice_id })} />
      <div>
        <Textarea
          label="Script"
          description="Paste a full episode sheet, or just the text to speak."
          autosize
          minRows={8}
          maxRows={16}
          dir="auto"
          classNames={{ input: 'script' }}
          value={script}
          onChange={(event) => setScript(event.currentTarget.value)}
        />
        <SheetSummary script={script} />
      </div>
      <Group align="flex-end">
        <div>
          <Text size="sm" fw={500} mb={4}>
            Quality
          </Text>
          <SegmentedControl
            value={project.quality}
            onChange={(quality) => update({ quality: quality as Quality })}
            data={[
              { value: 'fast', label: 'Fast' },
              { value: 'balanced', label: 'Balanced' },
              { value: 'best', label: 'Best' },
            ]}
          />
        </div>
        <NumberInput
          key={project.speed}
          label="Voice speed"
          w={110}
          min={0.6}
          max={1.5}
          step={0.05}
          decimalScale={2}
          clampBehavior="strict"
          defaultValue={project.speed}
          onBlur={(event) => {
            const speed = Number(event.currentTarget.value);
            if (speed >= 0.6 && speed !== project.speed) update({ speed });
          }}
        />
        <Select
          label="Background"
          w={200}
          allowDeselect={false}
          value={project.bed}
          onChange={(bed) => update({ bed: bed as BedChoice })}
          data={[
            { value: 'hum', label: 'Vocal hum' },
            { value: 'file', label: 'My own audio' },
            { value: 'none', label: 'None' },
          ]}
        />
        {project.bed === 'file' && (
          <FileButton accept="audio/*" onChange={(file) => file && uploadBed.mutate(file)}>
            {(props) => (
              <Button {...props} variant="default" loading={uploadBed.isPending}>
                Choose file
              </Button>
            )}
          </FileButton>
        )}
        <Button
          ml="auto"
          loading={create.isPending}
          disabled={!hasVoice || !script.trim()}
          onClick={() => create.mutate(undefined, { onSuccess: ({ id }) => onCreated(id) })}
        >
          Produce episode
        </Button>
      </Group>
    </Stack>
  );
}

/** Shows what the app understood before anything is produced. */
function SheetSummary({ script }: { script: string }) {
  const [settled] = useDebouncedValue(script, 400);
  const { data: sheet } = useQuery({
    queryKey: ['sheet', settled],
    queryFn: () => api.readSheet(settled),
    enabled: settled.trim() !== '',
    placeholderData: keepPreviousData,
  });
  if (!sheet || !script.trim()) return null;
  const sounds = sheet.chunks.reduce((sum, { cues }) => sum + cues.length, 0);
  return (
    <Text size="sm" mt="xs">
      {sheet.chunks.length} spoken lines and {sounds} sound effects found.
    </Text>
  );
}
