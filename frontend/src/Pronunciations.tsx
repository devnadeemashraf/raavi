import { Button, CloseButton, Group, Stack, Text, TextInput } from '@mantine/core';
import { useState } from 'react';
import { api, type Project } from './api';
import { useChange } from './hooks';

export function Pronunciations({ project }: { project: Project }) {
  const [word, setWord] = useState('');
  const [spoken, setSpoken] = useState('');
  const save = useChange(api.changeProject, 'projects');
  const entries = Object.entries(project.pronunciations);

  const store = (pronunciations: Project['pronunciations'], onSuccess?: () => void) =>
    save.mutate({ ...project, pronunciations }, { onSuccess });

  return (
    <Stack>
      <Text size="sm">
        If a word is always said wrong, write here how it sounds. You can add zabar, zer and pesh,
        or spell an English word in Urdu letters. New recordings in this project use it.
      </Text>
      <form
        onSubmit={(event) => {
          event.preventDefault();
          store({ ...project.pronunciations, [word.trim()]: spoken.trim() }, () => {
            setWord('');
            setSpoken('');
          });
        }}
      >
        <Group align="flex-end" wrap="nowrap">
          <TextInput
            label="Word"
            dir="auto"
            value={word}
            onChange={(event) => setWord(event.currentTarget.value)}
          />
          <TextInput
            label="Say it as"
            dir="auto"
            value={spoken}
            onChange={(event) => setSpoken(event.currentTarget.value)}
          />
          <Button type="submit" loading={save.isPending} disabled={!word.trim() || !spoken.trim()}>
            Add
          </Button>
        </Group>
      </form>
      {entries.map(([key, value]) => (
        <Group key={key} justify="space-between" wrap="nowrap">
          <Text>
            <bdi>{key}</bdi>: <bdi>{value}</bdi>
          </Text>
          <CloseButton
            aria-label={`Remove ${key}`}
            onClick={() => store(Object.fromEntries(entries.filter(([other]) => other !== key)))}
          />
        </Group>
      ))}
    </Stack>
  );
}
