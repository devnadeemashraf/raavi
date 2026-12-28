import { Paper, Text } from '@mantine/core';
import type { Language } from './api';
import { useMoods } from './hooks';

/** The line to read aloud, with Roman letters for readers who prefer them. */
export function ReadingLine({ language }: { language: Language }) {
  const { data } = useMoods();
  if (!data) return null;
  return (
    <Paper withBorder p="md">
      <Text size="xl" dir="auto" className="script">
        {data.lines[language]}
      </Text>
      {language !== 'en' && (
        <Text size="sm" c="dimmed" mt="xs">
          {data.roman}
        </Text>
      )}
    </Paper>
  );
}
