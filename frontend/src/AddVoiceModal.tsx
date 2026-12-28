import {
  Button,
  CloseButton,
  Divider,
  Group,
  Modal,
  SegmentedControl,
  Stack,
  Text,
  TextInput,
} from '@mantine/core';
import { Dropzone } from '@mantine/dropzone';
import { IconMicrophone, IconPlayerStopFilled, IconUpload } from '@tabler/icons-react';
import { useState } from 'react';
import { api, type Language, type Voice } from './api';
import { useChange, useRecorder } from './hooks';
import { ExampleButton } from './ExampleButton';
import { ReadingLine } from './ReadingLine';

interface Props {
  opened: boolean;
  onClose: () => void;
  onAdded: (voice: Voice) => void;
}

export function AddVoiceModal({ opened, onClose, onAdded }: Props) {
  return (
    <Modal opened={opened} onClose={onClose} title="Add voice" size="lg">
      <AddVoiceForm
        onAdded={(voice) => {
          onClose();
          onAdded(voice);
        }}
      />
    </Modal>
  );
}

function AddVoiceForm({ onAdded }: Pick<Props, 'onAdded'>) {
  const [name, setName] = useState('');
  const [language, setLanguage] = useState<Language>('ur');
  const [files, setFiles] = useState<File[]>([]);
  const addFiles = (more: File[]) => setFiles((current) => [...current, ...more]);
  const [reading, setReading] = useState<File | null>(null);
  const { recording, start, stop } = useRecorder(setReading);
  const add = useChange(
    () => api.addVoice(name.trim(), language, reading ? [reading] : files, reading !== null),
    'voices',
  );

  return (
    <Stack>
      <TextInput label="Name" value={name} onChange={(e) => setName(e.currentTarget.value)} />
      <div>
        <Text size="sm" fw={500} mb={4}>
          Language spoken in the sample
        </Text>
        <SegmentedControl
          value={language}
          disabled={recording}
          onChange={(value) => {
            setLanguage(value as Language);
            setReading(null);
          }}
          data={[
            { value: 'ur', label: 'Urdu' },
            { value: 'hi', label: 'Hindi' },
            { value: 'en', label: 'English' },
          ]}
        />
      </div>
      <ReadingLine language={language} />
      <Text size="sm">
        Read this line like a warm storyteller: relaxed and friendly, at a normal volume. You can
        add the other moods afterwards.
      </Text>
      <ExampleButton style="main" disabled={recording} />
      {recording ? (
        <Button color="red" leftSection={<IconPlayerStopFilled size={18} />} onClick={stop}>
          Stop recording
        </Button>
      ) : (
        <Button variant="default" leftSection={<IconMicrophone size={18} />} onClick={start}>
          {reading ? 'Record again' : 'Record this line'}
        </Button>
      )}
      {reading ? (
        <Text size="sm">The recording is ready.</Text>
      ) : (
        <>
          <Divider label="or use an existing recording" />
      <Dropzone onDrop={addFiles} accept={['audio/*', 'video/*']} disabled={add.isPending}>
        <Group justify="center" p="lg" style={{ pointerEvents: 'none' }}>
          <IconUpload />
          <div>
            <Text>Drop audio files here, or click to choose</Text>
            <Text size="sm" c="dimmed">
              5 to 30 seconds of one person, without music or echo
            </Text>
          </div>
        </Group>
      </Dropzone>
      {files.map((file, index) => (
        <Group key={index} justify="space-between" wrap="nowrap">
          <Text size="sm" truncate>
            {file.name}
          </Text>
          <CloseButton
            aria-label={`Remove ${file.name}`}
            onClick={() => setFiles(files.filter((_, other) => other !== index))}
          />
        </Group>
      ))}
        </>
      )}
      <Button
        loading={add.isPending}
        disabled={!name.trim() || (!reading && !files.length) || recording}
        onClick={() => add.mutate(undefined, { onSuccess: onAdded })}
      >
        Add voice
      </Button>
    </Stack>
  );
}
