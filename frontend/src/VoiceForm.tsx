import {
  ActionIcon,
  Button,
  Card,
  FileButton,
  Group,
  Stack,
  Text,
  Textarea,
  TextInput,
  Tooltip,
} from '@mantine/core';
import { IconMicrophone, IconPlayerStopFilled, IconUpload } from '@tabler/icons-react';
import { useState } from 'react';
import { api, audioUrl, type Moods, type Style, type Voice } from './api';
import { useChange, useMoods, useRecorder } from './hooks';
import { ExampleButton } from './ExampleButton';
import { PlayButton } from './PlayButton';
import { ReadingLine } from './ReadingLine';

export function VoiceForm({ voice, onSaved }: { voice: Voice; onSaved: () => void }) {
  const { data } = useMoods();
  const [name, setName] = useState(voice.name);
  const [edits, setEdits] = useState<Partial<Record<Style, string>>>({});
  const [recordingStyle, setRecordingStyle] = useState<Style | null>(null);
  const save = useChange(() => api.changeVoice(voice.id, { name, transcripts: edits }), 'voices');
  const isEmpty = !name.trim() || Object.values(edits).some((text) => !text.trim());
  if (!data) return null;

  return (
    <Stack>
      <TextInput label="Name" value={name} onChange={(e) => setName(e.currentTarget.value)} />
      <Text size="sm">
        Listen to the example of a mood, then read the line the same way. Copy the tone, not the
        voice. The words never change. Moods you skip
        use the closest one you recorded.
      </Text>
      <div style={{ position: 'sticky', top: 60, zIndex: 1 }}>
        <ReadingLine language={voice.language} />
      </div>
      {data.moods.map((mood) => {
        const transcript = voice.clips[mood.style]?.transcript;
        const isOwnText = transcript !== undefined && transcript !== data.lines[voice.language];
        return (
          <Card key={mood.style} withBorder padding="sm">
            <MoodRow
              voice={voice}
              mood={mood}
              locked={recordingStyle !== null && recordingStyle !== mood.style}
              onRecording={(active) => setRecordingStyle(active ? mood.style : null)}
              onAdded={() => setEdits(({ [mood.style]: _, ...others }) => others)}
            />
            {isOwnText && (
              <Textarea
                label="What is said in this sample"
                description="Correct any mistake: an exact text gives a closer voice."
                mt="sm"
                autosize
                dir="auto"
                classNames={{ input: 'script' }}
                value={edits[mood.style] ?? transcript}
                onChange={(e) => setEdits({ ...edits, [mood.style]: e.currentTarget.value })}
              />
            )}
          </Card>
        );
      })}
      <Button
        loading={save.isPending}
        disabled={isEmpty || recordingStyle !== null}
        onClick={() => save.mutate(undefined, { onSuccess: onSaved })}
      >
        Save
      </Button>
    </Stack>
  );
}

interface MoodRowProps {
  voice: Voice;
  mood: Moods['moods'][number];
  locked: boolean;
  onRecording: (active: boolean) => void;
  onAdded: () => void;
}

function MoodRow({ voice, mood, locked, onRecording, onAdded }: MoodRowProps) {
  const { style, label, direction } = mood;
  const clip = voice.clips[style];
  const add = useChange(
    ({ files, reading }: { files: File[]; reading: boolean }) =>
      api.addVoiceClip(voice.id, style, files, reading),
    'voices',
  );
  const { recording, start, stop } = useRecorder((file) => {
    onRecording(false);
    add.mutate({ files: [file], reading: true }, { onSuccess: onAdded });
  });

  return (
    <Group wrap="nowrap">
      <PlayButton url={audioUrl.voice(voice, style)} label={label} disabled={!clip || recording} />
      <div style={{ flex: 1 }}>
        <Text fw={500}>{label}</Text>
        <Text size="sm" c="dimmed">
          {direction}
        </Text>
        <ExampleButton style={style} disabled={recording || locked} />
      </div>
      {recording ? (
        <Button color="red" leftSection={<IconPlayerStopFilled size={18} />} onClick={stop}>
          Stop
        </Button>
      ) : (
        <Button
          variant={clip ? 'default' : 'light'}
          leftSection={<IconMicrophone size={18} />}
          loading={add.isPending}
          disabled={locked}
          onClick={async () => onRecording(await start())}
        >
          {clip ? 'Record again' : 'Record'}
        </Button>
      )}
      <FileButton
        multiple
        accept="audio/*,video/*"
        onChange={(files) =>
          files.length && add.mutate({ files, reading: false }, { onSuccess: onAdded })
        }
      >
        {(props) => (
          <Tooltip label="Use an existing recording">
            <ActionIcon
              {...props}
              variant="subtle"
              color="gray"
              size="lg"
              aria-label={`Use an existing recording for ${label}`}
              disabled={locked || recording || add.isPending}
            >
              <IconUpload size={18} />
            </ActionIcon>
          </Tooltip>
        )}
      </FileButton>
    </Group>
  );
}
