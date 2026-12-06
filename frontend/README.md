# Frontend

React 19, TypeScript, Vite, Tailwind CSS, Axios, and Lucide React. The responsive dashboard connects to persisted resume summaries, supports resume upload/management and analysis, displays saved job matches and skill gaps, and connects to Career Recommendations and Resume Improvement APIs. Interview Preparation and settings remain Coming Soon.

## Setup

```powershell
cd frontend
npm ci
npm run dev
```

The development server runs at `http://localhost:5173`.

The backend defaults to `http://localhost:8000`. To use another backend, copy `.env.example` to `.env.local` and set `VITE_API_BASE_URL`. Configure the backend's `CORS_ORIGINS` to include the frontend origin (by default, `http://localhost:5173`).

## Commands

```powershell
npm run dev
npm run build
npm run lint
npm test
npm run preview
```

## Environment

Set `VITE_API_BASE_URL` in `.env.local` if the backend does not run at `http://localhost:8000`.

## Component Structure

The resume workspace uses `src/services/api.ts` and `src/services/resumes.ts` to call the backend upload, list, and delete endpoints. The source layout separates reusable components, pages, layouts, API services, hooks, types, utilities, and assets.
