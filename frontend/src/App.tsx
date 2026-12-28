import {
  ActionIcon,
  AppShell,
  Badge,
  Button,
  Center,
  Container,
  Drawer,
  Group,
  Loader,
  Menu,
  Modal,
  Progress,
  ScrollArea,
  Select,
  Stack,
  Text,
  TextInput,
  Title,
} from '@mantine/core';
import { useDisclosure, useLocalStorage } from '@mantine/hooks';
import { IconAlphabetLatin, IconDots, IconPlus, IconTrash } from '@tabler/icons-react';
import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { api, type AppStatus, type Project } from './api';
import { Composer } from './Composer';
import { EpisodeList } from './EpisodeList';
import { EpisodeView } from './EpisodeView';
import { useChange, useEpisodes, useProjects } from './hooks';
import { Pronunciations } from './Pronunciations';

export function App() {
  const { data: status, isError } = useQuery({
    queryKey: ['status'],
    queryFn: api.status,
    refetchInterval: (query) => (query.state.data?.ready ? false : 1500),
  });

  if (isError) return <Message>The app is not running. Start it again with start.bat.</Message>;
  if (!status) return <Center h="100vh" children={<Loader />} />;
  return status.ready ? <Studio device={status.device} /> : <SetupScreen status={status} />;
}

function Message({ children }: { children: string }) {
  return (
    <Center h="100vh">
      <Text>{children}</Text>
    </Center>
  );
}

function SetupScreen({ status }: { status: AppStatus }) {
  const retry = useChange(api.retrySetup, 'status');
  const percent = Math.floor(status.progress * 100);
  return (
    <Center h="100vh" p="md">
      <Stack w={420}>
        <Title order={2}>{status.step || 'Starting'}</Title>
        <Text c="dimmed">
          This happens once and needs about 6 GB. If you close the app, it continues next time.
        </Text>
        <Progress value={percent} animated={!status.error} aria-label="Download progress" />
        <Text size="sm">{percent}%</Text>
        {status.error && (
          <>
            <Text c="red" size="sm">
              {status.error}
            </Text>
            <Button onClick={() => retry.mutate(undefined)}>Try again</Button>
          </>
        )}
      </Stack>
    </Center>
  );
}

function Studio({ device }: Pick<AppStatus, 'device'>) {
  const { data: projects } = useProjects();
  const [projectId, setProjectId] = useLocalStorage({ key: 'project', defaultValue: '' });
  if (!projects) return null;
  const project = projects.find(({ id }) => id === projectId) ?? projects[0];
  if (!project) {
    return (
      <Center h="100vh" p="md">
        <Stack w={420}>
          <Title order={2}>Create your first project</Title>
          <Text c="dimmed">
            A project keeps the voice, settings, pronunciations and episodes of one channel
            together.
          </Text>
          <ProjectForm onCreated={setProjectId} />
        </Stack>
      </Center>
    );
  }
  return (
    <Workspace
      key={project.id}
      project={project}
      projects={projects}
      device={device}
      onSwitch={setProjectId}
    />
  );
}

interface WorkspaceProps extends Pick<AppStatus, 'device'> {
  project: Project;
  projects: Project[];
  onSwitch: (id: string) => void;
}

function Workspace({ project, projects, device, onSwitch }: WorkspaceProps) {
  const [openId, setOpenId] = useState<string | null>(null);
  const [creating, create] = useDisclosure();
  const [pronouncing, pronounce] = useDisclosure();
  const { data: episodes = [] } = useEpisodes(project.id);
  const remove = useChange(api.deleteProject, 'projects');
  const episode = episodes.find(({ id }) => id === openId);

  return (
    <AppShell header={{ height: 60 }} navbar={{ width: 300, breakpoint: 'sm' }} padding="lg">
      <AppShell.Header>
        <Group h="100%" px="md" justify="space-between" wrap="nowrap">
          <Group gap="sm" wrap="nowrap">
            <Title order={3} visibleFrom="xs">
              Raavi
            </Title>
            <Select
              aria-label="Project"
              allowDeselect={false}
              value={project.id}
              onChange={(id) => id && onSwitch(id)}
              data={projects.map(({ id, name }) => ({ value: id, label: name }))}
            />
            <Menu>
              <Menu.Target>
                <ActionIcon variant="subtle" color="gray" aria-label="Project options">
                  <IconDots size={18} />
                </ActionIcon>
              </Menu.Target>
              <Menu.Dropdown>
                <Menu.Item leftSection={<IconPlus size={16} />} onClick={create.open}>
                  New project
                </Menu.Item>
                <Menu.Item
                  color="red"
                  leftSection={<IconTrash size={16} />}
                  onClick={() =>
                    confirm(`Delete "${project.name}" and all its episodes?`) &&
                    remove.mutate(project.id)
                  }
                >
                  Delete this project
                </Menu.Item>
              </Menu.Dropdown>
            </Menu>
            {device === 'cpu' && <Badge color="orange">No GPU found, this will be slow</Badge>}
          </Group>
          <Button
            variant="default"
            leftSection={<IconAlphabetLatin size={18} />}
            onClick={pronounce.open}
          >
            Pronunciations
          </Button>
        </Group>
      </AppShell.Header>
      <AppShell.Navbar p="md">
        <Button leftSection={<IconPlus size={18} />} onClick={() => setOpenId(null)}>
          New episode
        </Button>
        <ScrollArea mt="md" flex={1}>
          <EpisodeList episodes={episodes} openId={openId} onOpen={setOpenId} />
        </ScrollArea>
      </AppShell.Navbar>
      <AppShell.Main>
        <Container size="md" p={0}>
          {episode ? (
            <EpisodeView key={episode.id} episode={episode} onDeleted={() => setOpenId(null)} />
          ) : (
            <Composer project={project} onCreated={setOpenId} />
          )}
        </Container>
      </AppShell.Main>
      <Modal opened={creating} onClose={create.close} title="New project">
        <ProjectForm
          onCreated={(id) => {
            create.close();
            onSwitch(id);
          }}
        />
      </Modal>
      <Drawer
        opened={pronouncing}
        onClose={pronounce.close}
        position="right"
        title="Pronunciations"
      >
        <Pronunciations project={project} />
      </Drawer>
    </AppShell>
  );
}

function ProjectForm({ onCreated }: { onCreated: (id: string) => void }) {
  const [name, setName] = useState('');
  const create = useChange(api.addProject, 'projects');
  return (
    <form
      onSubmit={(event) => {
        event.preventDefault();
        create.mutate(name.trim(), { onSuccess: ({ id }) => onCreated(id) });
      }}
    >
      <Stack>
        <TextInput
          label="Project name"
          data-autofocus
          value={name}
          onChange={(event) => setName(event.currentTarget.value)}
        />
        <Button type="submit" loading={create.isPending} disabled={!name.trim()}>
          Create project
        </Button>
      </Stack>
    </form>
  );
}
