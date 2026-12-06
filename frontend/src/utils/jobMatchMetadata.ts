export interface JobMatchDisplay {
  title: string
}

export function getJobMatchDisplay(
  jobTitle: string | null | undefined,
  company: string | null | undefined,
  createdAt: string,
): JobMatchDisplay {
  const title = jobTitle?.trim() || null
  const companyName = company?.trim() || null

  if (title && companyName) {
    return { title: `${title} – ${companyName}` }
  }
  if (title) return { title }
  if (companyName) {
    return { title: companyName }
  }

  const date = new Date(createdAt)
  const formattedDate = Number.isNaN(date.getTime())
    ? 'Date unavailable'
    : date.toLocaleDateString(undefined, {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
      })
  return { title: `Job Match – ${formattedDate}` }
}
