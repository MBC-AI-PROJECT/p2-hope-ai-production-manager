import { demoProjects } from '../../mocks/ui-demo/demoData'
import { projectReadEnabled } from '../../shared/api/projectReadApi'

export function usesBackendProjectData(
  searchParams: URLSearchParams,
  projectKey?: string,
) {
  return projectReadEnabled && (
    searchParams.get('source') === 'backend' ||
    (projectKey !== undefined && !demoProjects.some((project) => project.key === projectKey))
  )
}
