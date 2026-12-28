import {
  ActionIcon,
  Button,
  Card,
  Group,
  Menu,
  Modal,
  Radio,
  SimpleGrid,
} from '@mantine/core';
import { IconDots, IconPencil, IconPlus, IconTrash } from '@tabler/icons-react';
import { useState } from 'react';
import { AddVoiceModal } from './AddVoiceModal';
import { api, audioUrl } from './api';
import { useChange, useVoices } from './hooks';
import { PlayButton } from './PlayButton';
import { VoiceForm } from './VoiceForm';

interface Props {
  value: string;
  onChange: (id: string) => void;
}

export function VoicePicker({ value, onChange }: Props) {
  const { data: voices = [] } = useVoices();
  const [adding, setAdding] = useState(false);
  const [editing, setEditing] = useState<string | null>(null);
  const edited = voices.find(({ id }) => id === editing);
  const remove = useChange(api.deleteVoice, 'voices');

  return (
    <Radio.Group label="Voice" value={value} onChange={onChange}>
      <SimpleGrid cols={{ base: 1, xs: 2, md: 3 }} mt="xs">
        {voices.map((voice) => (
          <Card key={voice.id} withBorder padding="sm">
            <Group wrap="nowrap" gap="xs">
              <PlayButton url={audioUrl.voice(voice, 'main')} label={voice.name} />
              <Radio value={voice.id} label={voice.name} flex={1} />
              <Menu position="bottom-end">
                <Menu.Target>
                  <ActionIcon variant="subtle" color="gray" aria-label={`Options: ${voice.name}`}>
                    <IconDots size={16} />
                  </ActionIcon>
                </Menu.Target>
                <Menu.Dropdown>
                  <Menu.Item
                    leftSection={<IconPencil size={16} />}
                    onClick={() => setEditing(voice.id)}
                  >
                    Record moods and edit
                  </Menu.Item>
                  <Menu.Item
                    color="red"
                    leftSection={<IconTrash size={16} />}
                    onClick={() =>
                      confirm(`Delete the voice "${voice.name}"?`) && remove.mutate(voice.id)
                    }
                  >
                    Delete
                  </Menu.Item>
                </Menu.Dropdown>
              </Menu>
            </Group>
          </Card>
        ))}
        <Button
          variant="default"
          h="100%"
          mih={56}
          leftSection={<IconPlus size={18} />}
          onClick={() => setAdding(true)}
        >
          Add voice
        </Button>
      </SimpleGrid>
      <AddVoiceModal
        opened={adding}
        onClose={() => setAdding(false)}
        onAdded={(voice) => {
          onChange(voice.id);
          setEditing(voice.id);
        }}
      />
      <Modal
        opened={edited !== undefined}
        onClose={() => setEditing(null)}
        title="Voice samples"
        size="xl"
      >
        {edited && <VoiceForm voice={edited} onSaved={() => setEditing(null)} />}
      </Modal>
    </Radio.Group>
  );
}
