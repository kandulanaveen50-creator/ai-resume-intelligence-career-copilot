import { useState, type FormEvent } from 'react'
import { ArrowRight, Trash2 } from 'lucide-react'
import packageInfo from '../../package.json'

import type { Resume } from '../types/resume'
import {
  applyThemePreference,
  saveWorkspacePreferences,
  type EmploymentType,
  type ThemePreference,
  type WorkspacePreferences,
} from '../utils/workspacePreferences'

const domains = [
  'AI/ML',
  'Software Development',
  'Data Science',
  'Web Development',
  'Backend Engineering',
  'Other',
]
const employmentTypes: EmploymentType[] = ['Full-time', 'Internship']

interface WorkspaceSettingsPageProps {
  resumes: Resume[]
  preferences: WorkspacePreferences
  preferencesError: string
  deleteFeedback: { kind: 'success' | 'error'; message: string } | null
  onPreferencesSaved: (preferences: WorkspacePreferences) => void
  onDeleteResume: (resume: Resume) => void
  onNavigateToDashboard: () => void
}

function isValidEmail(email: string): boolean {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)
}

export function WorkspaceSettingsPage({
  resumes,
  preferences,
  preferencesError,
  deleteFeedback,
  onPreferencesSaved,
  onDeleteResume,
  onNavigateToDashboard,
}: WorkspaceSettingsPageProps) {
  const [form, setForm] = useState(preferences)
  const [preferredRolesText, setPreferredRolesText] = useState(
    preferences.job.preferredRoles.join(', '),
  )
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const hasDeletedDefault = Boolean(
    preferences.defaultResumeId
    && !resumes.some((resume) => resume.id === preferences.defaultResumeId),
  )
  const selectedDefaultResumeId = resumes.some((resume) => resume.id === form.defaultResumeId)
    ? form.defaultResumeId
    : resumes.some((resume) => resume.id === preferences.defaultResumeId)
      ? preferences.defaultResumeId
      : null

  function updateProfile(key: keyof WorkspacePreferences['profile'], value: string) {
    setForm((current) => ({ ...current, profile: { ...current.profile, [key]: value } }))
  }

  function toggleEmploymentType(value: EmploymentType) {
    setForm((current) => {
      const employmentTypes = current.job.employmentTypes.includes(value)
        ? current.job.employmentTypes.filter((item) => item !== value)
        : [...current.job.employmentTypes, value]
      return { ...current, job: { ...current.job, employmentTypes } }
    })
  }

  function togglePreferredDomain(value: string) {
    setForm((current) => {
      const preferredDomains = current.job.preferredDomains.includes(value)
        ? current.job.preferredDomains.filter((item) => item !== value)
        : [...current.job.preferredDomains, value]
      return { ...current, job: { ...current.job, preferredDomains } }
    })
  }

  function validateAndSave(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setSuccess('')

    const profile = {
      fullName: form.profile.fullName.trim(),
      email: form.profile.email.trim(),
      education: form.profile.education.trim(),
      currentDegree: form.profile.currentDegree.trim(),
      graduationYear: form.profile.graduationYear.trim(),
    }
    const roles = preferredRolesText
      .split(/[,\n]/)
      .map((role) => role.trim())
      .filter(Boolean)

    if (profile.fullName.length > 120 || profile.education.length > 160 || profile.currentDegree.length > 120) {
      setError('Name, education, and degree fields exceed their allowed length.')
      return
    }
    if (profile.email.length > 254 || (profile.email && !isValidEmail(profile.email))) {
      setError('Enter a valid email address up to 254 characters long.')
      return
    }
    if (profile.graduationYear) {
      const year = Number(profile.graduationYear)
      if (!/^\d{4}$/.test(profile.graduationYear) || year < 1900 || year > new Date().getFullYear() + 10) {
        setError('Enter a graduation year between 1900 and 10 years from now.')
        return
      }
    }
    if (preferredRolesText.length > 600 || roles.length > 10 || roles.some((role) => role.length > 100)) {
      setError('Enter at most 10 preferred roles, each no longer than 100 characters.')
      return
    }
    if (form.job.preferredLocation.trim().length > 120) {
      setError('Preferred work location must be 120 characters or fewer.')
      return
    }

    const nextPreferences: WorkspacePreferences = {
      ...form,
      profile,
      job: {
        ...form.job,
        preferredRoles: [...new Set(roles)],
        preferredLocation: form.job.preferredLocation.trim(),
      },
      defaultResumeId: selectedDefaultResumeId,
    }

    try {
      saveWorkspacePreferences(nextPreferences)
      onPreferencesSaved(nextPreferences)
      setSuccess('Workspace preferences saved in this browser.')
    } catch {
      setError('Preferences could not be saved in this browser. Check local storage access and try again.')
    }
  }

  function handleThemeChange(theme: ThemePreference) {
    setForm((current) => ({ ...current, theme }))
    applyThemePreference(theme)
    setSuccess('')
  }

  return (
    <div className="space-y-6">
      <p className="rounded-lg border border-indigo-100 bg-indigo-50 px-4 py-3 text-sm text-indigo-900">
        Profile and job preferences are stored only in this browser. This workspace has no sign-in or profile-sync service.
      </p>
      {preferencesError && <p role="alert" className="rounded-lg bg-amber-50 px-4 py-3 text-sm text-amber-900">{preferencesError}</p>}
      {error && <p role="alert" className="rounded-lg bg-red-50 px-4 py-3 text-sm text-red-800">{error}</p>}
      {success && <p role="status" className="rounded-lg bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{success}</p>}
      {deleteFeedback && (
        <p
          role={deleteFeedback.kind === 'error' ? 'alert' : 'status'}
          className={`rounded-lg px-4 py-3 text-sm ${deleteFeedback.kind === 'error' ? 'bg-red-50 text-red-800' : 'bg-emerald-50 text-emerald-800'}`}
        >
          {deleteFeedback.message}
        </p>
      )}

      <form onSubmit={validateAndSave} className="space-y-6">
        <section aria-labelledby="profile-settings-heading" className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7">
          <h3 id="profile-settings-heading" className="text-lg font-semibold">Profile information</h3>
          <p className="mt-1 text-sm text-slate-500">Enter only details you want to keep on this device. Nothing is inferred from your resume.</p>
          <div className="mt-5 grid gap-4 sm:grid-cols-2">
            <label className="text-sm font-medium text-slate-700">
              Full name
              <input aria-label="Full name" maxLength={120} value={form.profile.fullName} onChange={(event) => updateProfile('fullName', event.target.value)} className="mt-2 w-full rounded-lg border border-slate-300 bg-white px-3 py-2" />
            </label>
            <label className="text-sm font-medium text-slate-700">
              Email address
              <input aria-label="Email address" type="email" maxLength={254} value={form.profile.email} onChange={(event) => updateProfile('email', event.target.value)} className="mt-2 w-full rounded-lg border border-slate-300 bg-white px-3 py-2" />
            </label>
            <label className="text-sm font-medium text-slate-700">
              Education
              <input aria-label="Education" maxLength={160} value={form.profile.education} onChange={(event) => updateProfile('education', event.target.value)} className="mt-2 w-full rounded-lg border border-slate-300 bg-white px-3 py-2" />
            </label>
            <label className="text-sm font-medium text-slate-700">
              Current degree
              <input aria-label="Current degree" maxLength={120} value={form.profile.currentDegree} onChange={(event) => updateProfile('currentDegree', event.target.value)} className="mt-2 w-full rounded-lg border border-slate-300 bg-white px-3 py-2" />
            </label>
            <label className="text-sm font-medium text-slate-700 sm:max-w-xs">
              Graduation year
              <input aria-label="Graduation year" inputMode="numeric" maxLength={4} value={form.profile.graduationYear} onChange={(event) => updateProfile('graduationYear', event.target.value)} className="mt-2 w-full rounded-lg border border-slate-300 bg-white px-3 py-2" />
            </label>
          </div>
        </section>

        <section aria-labelledby="job-preferences-heading" className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7">
          <h3 id="job-preferences-heading" className="text-lg font-semibold">Job preferences</h3>
          <p className="mt-1 text-sm text-slate-500">Saved preferences can be reused as job-title suggestions in Job Matching.</p>
          <div className="mt-5 grid gap-5 md:grid-cols-2">
            <label className="text-sm font-medium text-slate-700">
              Preferred job roles
              <textarea aria-label="Preferred job roles" rows={3} maxLength={600} value={preferredRolesText} onChange={(event) => setPreferredRolesText(event.target.value)} placeholder="Python Developer, Data Analyst" className="mt-2 w-full rounded-lg border border-slate-300 bg-white px-3 py-2" />
              <span className="mt-1 block text-xs font-normal text-slate-500">Separate roles with commas or new lines.</span>
            </label>
            <label className="text-sm font-medium text-slate-700">
              Preferred work location
              <input aria-label="Preferred work location" maxLength={120} value={form.job.preferredLocation} onChange={(event) => setForm((current) => ({ ...current, job: { ...current.job, preferredLocation: event.target.value } }))} placeholder="City, region, or Remote" className="mt-2 w-full rounded-lg border border-slate-300 bg-white px-3 py-2" />
            </label>
            <fieldset>
              <legend className="text-sm font-medium text-slate-700">Preferred employment type</legend>
              <div className="mt-2 flex flex-wrap gap-4">
                {employmentTypes.map((type) => (
                  <label key={type} className="inline-flex items-center gap-2 text-sm text-slate-700">
                    <input type="checkbox" checked={form.job.employmentTypes.includes(type)} onChange={() => toggleEmploymentType(type)} />
                    {type}
                  </label>
                ))}
              </div>
            </fieldset>
            <fieldset>
              <legend className="text-sm font-medium text-slate-700">Preferred domain</legend>
              <div className="mt-2 grid gap-2 sm:grid-cols-2">
                {domains.map((domain) => (
                  <label key={domain} className="inline-flex items-center gap-2 text-sm text-slate-700">
                    <input type="checkbox" checked={form.job.preferredDomains.includes(domain)} onChange={() => togglePreferredDomain(domain)} />
                    {domain}
                  </label>
                ))}
              </div>
            </fieldset>
          </div>
        </section>

        <section aria-labelledby="resume-preferences-heading" className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7">
          <h3 id="resume-preferences-heading" className="text-lg font-semibold">Resume preferences</h3>
          <p className="mt-1 text-sm text-slate-500">The default resume is used to preselect a resume in analysis and career tools.</p>
          <label className="mt-4 block max-w-xl text-sm font-medium text-slate-700">
            Default resume
            <select aria-label="Default resume" value={selectedDefaultResumeId ?? ''} onChange={(event) => setForm((current) => ({ ...current, defaultResumeId: event.target.value || null }))} className="mt-2 w-full rounded-lg border border-slate-300 bg-white px-3 py-2">
              <option value="">No default resume</option>
              {resumes.map((resume) => (
                <option key={resume.id} value={resume.id}>{resume.original_filename}</option>
              ))}
            </select>
          </label>
          {hasDeletedDefault && <p role="status" className="mt-2 text-sm text-amber-800">The previously selected default resume is no longer available. Choose another or save with no default.</p>}
          {selectedDefaultResumeId && (
            <p className="mt-2 text-sm text-slate-600">Selected: {resumes.find((resume) => resume.id === selectedDefaultResumeId)?.original_filename}</p>
          )}
        </section>

        <section aria-labelledby="appearance-heading" className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7">
          <h3 id="appearance-heading" className="text-lg font-semibold">Appearance</h3>
          <fieldset className="mt-4">
            <legend className="text-sm font-medium text-slate-700">Theme</legend>
            <div className="mt-2 flex flex-wrap gap-4">
              {(['light', 'dark', 'system'] as const).map((theme) => (
                <label key={theme} className="inline-flex items-center gap-2 text-sm capitalize text-slate-700">
                  <input type="radio" name="theme" value={theme} checked={form.theme === theme} onChange={() => handleThemeChange(theme)} />
                  {theme === 'system' ? 'System default' : `${theme} theme`}
                </label>
              ))}
            </div>
          </fieldset>
        </section>

        <section aria-labelledby="privacy-heading" className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7">
          <h3 id="privacy-heading" className="text-lg font-semibold">Privacy and resume data</h3>
          <p className="mt-2 text-sm leading-6 text-slate-600">
            Resume files are stored by the configured backend storage, with extracted text and analyses in the configured application database. Deleting a resume removes its uploaded file and resume-linked records from the active application storage. Backup or external-system retention is not verified.
          </p>
          <div className="mt-4 divide-y divide-slate-100">
            {resumes.length === 0 ? (
              <p className="py-4 text-sm text-slate-500">No resumes are available to delete.</p>
            ) : resumes.map((resume) => (
              <div key={resume.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                <div>
                  <p className="text-sm font-medium text-slate-800">{resume.original_filename}</p>
                  <p className="text-xs text-slate-500">{resume.processing_status}</p>
                </div>
                <button type="button" onClick={() => onDeleteResume(resume)} className="inline-flex items-center gap-2 rounded-lg border border-red-200 px-3 py-2 text-sm font-medium text-red-700 hover:bg-red-50">
                  <Trash2 aria-hidden="true" className="size-4" />
                  Delete resume
                </button>
              </div>
            ))}
          </div>
        </section>

        <section aria-labelledby="workspace-info-heading" className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7">
          <h3 id="workspace-info-heading" className="text-lg font-semibold">Workspace information</h3>
          <dl className="mt-4 grid gap-4 sm:grid-cols-2">
            <div><dt className="text-xs font-medium uppercase text-slate-500">Application</dt><dd className="mt-1 text-sm text-slate-800">AI-Powered Resume Intelligence &amp; Career Copilot</dd></div>
            <div><dt className="text-xs font-medium uppercase text-slate-500">Version</dt><dd className="mt-1 text-sm text-slate-800">{packageInfo.version}</dd></div>
            <div><dt className="text-xs font-medium uppercase text-slate-500">Technology stack</dt><dd className="mt-1 text-sm text-slate-800">React, TypeScript, FastAPI, Python, SQLAlchemy, SQLite/PostgreSQL</dd></div>
            <div><dt className="text-xs font-medium uppercase text-slate-500">About</dt><dd className="mt-1 text-sm text-slate-800">A resume-focused workspace for explainable career insights, job matching, and interview practice.</dd></div>
          </dl>
        </section>

        <div className="flex flex-wrap items-center justify-between gap-3">
          <button type="button" onClick={onNavigateToDashboard} className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50">
            Back to Dashboard <ArrowRight aria-hidden="true" className="size-4" />
          </button>
          <button type="submit" className="rounded-lg bg-indigo-700 px-5 py-2.5 text-sm font-semibold text-white hover:bg-indigo-800">
            Save preferences
          </button>
        </div>
      </form>
    </div>
  )
}
