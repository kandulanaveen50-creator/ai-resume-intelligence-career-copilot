export type ThemePreference = 'light' | 'dark' | 'system'
export type EmploymentType = 'Full-time' | 'Internship'

export interface WorkspacePreferences {
  profile: {
    fullName: string
    email: string
    education: string
    currentDegree: string
    graduationYear: string
  }
  job: {
    preferredRoles: string[]
    preferredLocation: string
    employmentTypes: EmploymentType[]
    preferredDomains: string[]
  }
  defaultResumeId: string | null
  theme: ThemePreference
}

export const PREFERENCES_STORAGE_KEY = 'career-copilot.workspace-preferences'

const domains = [
  'AI/ML',
  'Software Development',
  'Data Science',
  'Web Development',
  'Backend Engineering',
  'Other',
]
const employmentTypes: EmploymentType[] = ['Full-time', 'Internship']

export function createDefaultWorkspacePreferences(): WorkspacePreferences {
  return {
    profile: {
      fullName: '',
      email: '',
      education: '',
      currentDegree: '',
      graduationYear: '',
    },
    job: {
      preferredRoles: [],
      preferredLocation: '',
      employmentTypes: [],
      preferredDomains: [],
    },
    defaultResumeId: null,
    theme: 'system',
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function readString(value: unknown, fallback: string): string {
  if (value === undefined) return fallback
  if (typeof value !== 'string') throw new Error('Saved workspace preferences contain invalid text values.')
  return value
}

function readStringList(value: unknown, fallback: string[], allowed?: string[]): string[] {
  if (value === undefined) return fallback
  if (
    !Array.isArray(value)
    || !value.every((item) => typeof item === 'string' && (!allowed || allowed.includes(item)))
  ) {
    throw new Error('Saved workspace preferences contain an invalid list.')
  }
  return [...new Set(value.map((item) => item.trim()).filter(Boolean))]
}

export function readWorkspacePreferences(): WorkspacePreferences {
  const saved = window.localStorage.getItem(PREFERENCES_STORAGE_KEY)
  if (!saved) return createDefaultWorkspacePreferences()

  let parsed: unknown
  try {
    parsed = JSON.parse(saved)
  } catch {
    throw new Error('Saved workspace preferences could not be read. Review or replace them in Settings.')
  }
  if (!isRecord(parsed)) {
    throw new Error('Saved workspace preferences have an invalid format.')
  }
  if (
    (parsed.profile !== undefined && !isRecord(parsed.profile))
    || (parsed.job !== undefined && !isRecord(parsed.job))
  ) {
    throw new Error('Saved workspace preferences contain invalid sections.')
  }

  const defaults = createDefaultWorkspacePreferences()
  const profile = isRecord(parsed.profile) ? parsed.profile : {}
  const job = isRecord(parsed.job) ? parsed.job : {}
  const theme = parsed.theme ?? defaults.theme
  const savedDefaultResumeId = parsed.defaultResumeId ?? null
  if (theme !== 'light' && theme !== 'dark' && theme !== 'system') {
    throw new Error('Saved workspace preferences contain an invalid theme.')
  }
  if (savedDefaultResumeId !== null && typeof savedDefaultResumeId !== 'string') {
    throw new Error('Saved workspace preferences contain an invalid default resume.')
  }

  return {
    profile: {
      fullName: readString(profile.fullName, defaults.profile.fullName),
      email: readString(profile.email, defaults.profile.email),
      education: readString(profile.education, defaults.profile.education),
      currentDegree: readString(profile.currentDegree, defaults.profile.currentDegree),
      graduationYear: readString(profile.graduationYear, defaults.profile.graduationYear),
    },
    job: {
      preferredRoles: readStringList(job.preferredRoles, defaults.job.preferredRoles),
      preferredLocation: readString(job.preferredLocation, defaults.job.preferredLocation),
      employmentTypes: readStringList(
        job.employmentTypes,
        defaults.job.employmentTypes,
        employmentTypes,
      ) as EmploymentType[],
      preferredDomains: readStringList(job.preferredDomains, defaults.job.preferredDomains, domains),
    },
    defaultResumeId: savedDefaultResumeId || null,
    theme,
  }
}

export function saveWorkspacePreferences(preferences: WorkspacePreferences): void {
  window.localStorage.setItem(PREFERENCES_STORAGE_KEY, JSON.stringify(preferences))
}

export function applyThemePreference(theme: ThemePreference): void {
  const systemPrefersDark = typeof window.matchMedia === 'function'
    && window.matchMedia('(prefers-color-scheme: dark)').matches
  document.documentElement.dataset.themePreference = theme
  document.documentElement.dataset.theme = theme === 'system'
    ? systemPrefersDark ? 'dark' : 'light'
    : theme
}
