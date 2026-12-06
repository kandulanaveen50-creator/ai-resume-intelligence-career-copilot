import { beforeEach, describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

import type { Resume } from '../types/resume'
import {
  createDefaultWorkspacePreferences,
  PREFERENCES_STORAGE_KEY,
  readWorkspacePreferences,
  type WorkspacePreferences,
} from '../utils/workspacePreferences'
import { WorkspaceSettingsPage } from './WorkspaceSettingsPage'

const resume: Resume = {
  id: 'resume-one',
  original_filename: 'candidate.pdf',
  file_type: 'pdf',
  mime_type: 'application/pdf',
  size_bytes: 4096,
  status: 'uploaded',
  processing_status: 'completed',
  processing_error: null,
  created_at: '2026-12-01T10:00:00Z',
  updated_at: '2026-12-01T10:00:00Z',
}

function renderSettings(
  preferences = createDefaultWorkspacePreferences(),
  resumes: Resume[] = [resume],
  onPreferencesSaved = vi.fn(),
) {
  return render(
    <WorkspaceSettingsPage
      resumes={resumes}
      preferences={preferences}
      preferencesError=""
      deleteFeedback={null}
      onPreferencesSaved={onPreferencesSaved}
      onDeleteResume={vi.fn()}
      onNavigateToDashboard={vi.fn()}
    />,
  )
}

describe('workspace settings', () => {
  beforeEach(() => {
    window.localStorage.clear()
    document.documentElement.dataset.theme = 'light'
    delete document.documentElement.dataset.themePreference
  })

  it('renders local profile, job, resume, appearance, privacy, and workspace settings', () => {
    renderSettings()

    expect(screen.getByRole('heading', { name: 'Profile information' })).toBeInTheDocument()
    expect(screen.getByRole('textbox', { name: 'Full name' })).toHaveValue('')
    expect(screen.getByRole('textbox', { name: 'Email address' })).toHaveValue('')
    expect(screen.getByRole('checkbox', { name: 'Internship' })).toBeInTheDocument()
    expect(screen.getByRole('combobox', { name: 'Default resume' })).toHaveValue('')
    expect(screen.getAllByText('candidate.pdf')).toHaveLength(2)
    expect(screen.getByText(/no sign-in or profile-sync service/)).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Workspace information' })).toBeInTheDocument()
    expect(screen.getByText('0.0.0')).toBeInTheDocument()
  })

  it('saves validated preferences locally and restores them on a new page instance', async () => {
    const user = userEvent.setup()
    const saved = vi.fn()
    const firstRender = renderSettings(createDefaultWorkspacePreferences(), [resume], saved)

    await user.type(screen.getByRole('textbox', { name: 'Full name' }), 'Alex Candidate')
    await user.type(screen.getByRole('textbox', { name: 'Email address' }), 'alex@example.com')
    await user.type(screen.getByRole('textbox', { name: 'Preferred job roles' }), 'Python Developer, Data Analyst')
    await user.type(screen.getByRole('textbox', { name: 'Preferred work location' }), 'Remote')
    await user.click(screen.getByRole('checkbox', { name: 'Full-time' }))
    await user.click(screen.getByRole('checkbox', { name: 'AI/ML' }))
    await user.selectOptions(screen.getByRole('combobox', { name: 'Default resume' }), resume.id)
    await user.click(screen.getByRole('radio', { name: 'dark theme' }))
    await user.click(screen.getByRole('button', { name: 'Save preferences' }))

    expect(await screen.findByRole('status')).toHaveTextContent('saved in this browser')
    expect(saved).toHaveBeenCalledOnce()
    expect(document.documentElement.dataset.theme).toBe('dark')
    expect(JSON.parse(window.localStorage.getItem(PREFERENCES_STORAGE_KEY) ?? '{}')).toMatchObject({
      profile: { fullName: 'Alex Candidate', email: 'alex@example.com' },
      job: {
        preferredRoles: ['Python Developer', 'Data Analyst'],
        preferredLocation: 'Remote',
        employmentTypes: ['Full-time'],
        preferredDomains: ['AI/ML'],
      },
      defaultResumeId: resume.id,
      theme: 'dark',
    })

    firstRender.unmount()
    const restoredPreferences: WorkspacePreferences = readWorkspacePreferences()
    renderSettings(restoredPreferences)
    expect(screen.getByRole('textbox', { name: 'Full name' })).toHaveValue('Alex Candidate')
    expect(screen.getByRole('textbox', { name: 'Preferred job roles' })).toHaveValue('Python Developer, Data Analyst')
    expect(screen.getByRole('combobox', { name: 'Default resume' })).toHaveValue(resume.id)
  })

  it('rejects invalid profile input without persisting it', async () => {
    const user = userEvent.setup()
    renderSettings()
    await user.type(screen.getByRole('textbox', { name: 'Email address' }), 'not-an-email')
    await user.type(screen.getByRole('textbox', { name: 'Graduation year' }), '1800')
    fireEvent.submit(screen.getByRole('button', { name: 'Save preferences' }).closest('form')!)

    expect(await screen.findByRole('alert')).toHaveTextContent('valid email address')
    expect(window.localStorage.getItem(PREFERENCES_STORAGE_KEY)).toBeNull()
  })

  it('clears a deleted default reference and permits selecting a replacement', async () => {
    const user = userEvent.setup()
    const preferences = {
      ...createDefaultWorkspacePreferences(),
      defaultResumeId: 'deleted-resume',
    }
    renderSettings(preferences, [resume])

    expect(screen.getByRole('status')).toHaveTextContent('no longer available')
    expect(screen.getByRole('combobox', { name: 'Default resume' })).toHaveValue('')
    await user.selectOptions(screen.getByRole('combobox', { name: 'Default resume' }), resume.id)
    await user.click(screen.getByRole('button', { name: 'Save preferences' }))

    expect(JSON.parse(window.localStorage.getItem(PREFERENCES_STORAGE_KEY) ?? '{}').defaultResumeId).toBe(resume.id)
  })

  it('surfaces local storage write failures', async () => {
    const user = userEvent.setup()
    const setItem = vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
      throw new Error('Storage disabled')
    })
    renderSettings()
    await user.click(screen.getByRole('button', { name: 'Save preferences' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('could not be saved in this browser')
    setItem.mockRestore()
  })
})
