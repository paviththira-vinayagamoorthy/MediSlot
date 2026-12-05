# MediSlot frontend

Responsive React/Vite client for the MediSlot FastAPI service. Doctor, specialty, availability, appointment, and admin doctor data are loaded from the API.

## Requirements

- Node.js 18 or newer
- npm
- MediSlot backend running and reachable from the browser

## Run locally

```sh
cd frontend
npm install
copy .env.example .env
npm run dev
```

Set `VITE_API_BASE_URL` in the frontend `.env` to the FastAPI origin (default `http://localhost:8000`). The backend must allow the frontend origin in its CORS configuration. Patient registration is public; doctor and admin accounts must be created through the backend's admin workflow. Sign-in requires an existing account.

## Production build

```sh
npm run build
npm run preview
```

## Project structure

- `src/services/api.js` — configured JSON client, bearer token attachment, and API error handling.
- `src/services/clinicService.js` — frontend data adapter for the backend API schemas.
- `src/contexts/AuthContext.jsx` — in-memory authentication state and token expiry/logout behavior.
- `src/components/` — shared navigation, cards, form controls, and protected dashboard layout.
- `src/App.jsx` — public pages, role-protected dashboards, and API-backed interactions.
- `src/styles.css` — responsive plain CSS.

JWTs remain in memory and are not written to local or session storage. The current backend does not provide admin patient-list or profile-edit endpoints, so those views are explicitly unavailable/read-only. Existing doctor imagery is retained as a presentation fallback because doctor image URLs are not part of the API schema.
