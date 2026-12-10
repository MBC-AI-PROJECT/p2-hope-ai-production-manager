import { useState, type ReactNode } from 'react'
import { OfficePMContext } from './officePMContext'
import { createOfficePMRuns } from './officePMRuns'
import { request } from './officeApi'

export default function OfficePMProvider({ children }: {children: ReactNode}) {
  const [runs] = useState(() => createOfficePMRuns((path, body, key) =>
    request(path, body, key, AbortSignal.timeout(15_000))))
  return <OfficePMContext.Provider value={runs}>{children}</OfficePMContext.Provider>
}