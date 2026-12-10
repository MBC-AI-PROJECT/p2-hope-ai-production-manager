import { createContext } from 'react'
import type { OfficePMRuns } from './officePMRuns'

export const OfficePMContext = createContext<OfficePMRuns | null>(null)