# GapFinder AI frontend

This Vite + React app is deployed on Vercel from the `frontend` directory.

## Production deployment

- Build command: `npm run build`
- Output directory: `dist`
- Set `VITE_API_URL` to the backend API base URL ending in `/api/v1`.
- The current backend is `https://gapfinder-api-zyvi.onrender.com/api/v1`.
- `vercel.json` rewrites client-side routes to `index.html`.

The API URL is public client configuration, not a secret. Keep API keys and other secrets on the backend only.
