import { useInfiniteQuery, useQuery } from '@tanstack/react-query'
import {
  getProject,
  getProjectHealth,
  listProjects,
} from '../../shared/api/projectReadApi'

const retryReadQuery = false

export function useProjectHealth(enabled: boolean) {
  return useQuery({
    queryKey: ['backend-read', 'health'],
    queryFn: ({ signal }) => getProjectHealth(signal),
    enabled,
    retry: retryReadQuery,
    refetchOnWindowFocus: false,
  })
}

export function useBackendProjectList(enabled: boolean) {
  const health = useProjectHealth(enabled)
  const projects = useInfiniteQuery({
    queryKey: ['backend-read', 'projects'],
    queryFn: ({ pageParam, signal }) => listProjects(pageParam, signal),
    initialPageParam: null as string | null,
    getNextPageParam: (lastPage) =>
      lastPage.next_cursor === null ? undefined : lastPage.next_cursor,
    enabled: enabled && health.isSuccess,
    retry: retryReadQuery,
    refetchOnWindowFocus: false,
  })

  return { health, projects }
}

export function useBackendProject(
  projectId: string | undefined,
  enabled: boolean,
) {
  const health = useProjectHealth(enabled)
  const project = useQuery({
    queryKey: ['backend-read', 'project', projectId],
    queryFn: ({ signal }) => {
      if (projectId === undefined) {
        throw new Error('A project ID is required for a detail request.')
      }

      return getProject(projectId, signal)
    },
    enabled: enabled && health.isSuccess && projectId !== undefined,
    retry: retryReadQuery,
    refetchOnWindowFocus: false,
  })

  return { health, project }
}
