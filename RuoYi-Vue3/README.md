# guqin-admin

Admin console of the Guqin Digitalization Platform. It serves operations and content staff and provides visual maintenance for pieces, schools, techniques, tunings, and core system settings.

## Overview

Built as a secondary development of RuoYi-Vue3, this project provides a back-office console covering permission menus, content entry, data maintenance, operations management, and platform configuration.

## Tech stack

- Vue 3
- Vite
- Element Plus
- Pinia
- Vue Router
- Axios
- RuoYi-Vue3

## Related repositories

| Repository | Description |
| --- | --- |
| [guqin-backend](https://github.com/jiangyi3265/guqin-backend) | Backend service providing the unified API, permissions, and business data management |
| [guqin-admin](https://github.com/jiangyi3265/guqin-admin) | Admin console for operations and content maintenance |
| [guqin-app](https://github.com/jiangyi3265/guqin-app) | User-facing app for guqin learning, score transcription, and content presentation |

## Quick start

### 1. Prerequisites

- Node.js 18+
- npm 9+

### 2. Install dependencies

```bash
npm install
```

### 3. Start the development server

```bash
npm run dev
```

### 4. Production build

```bash
npm run build:prod
```

When integrating, make sure `guqin-backend` is running locally and check the API base URL configured in `.env.development`.

## Resume blurb

A project description you can use on a resume:

> Developed the admin console of the Guqin Digitalization Platform, building the operations dashboard with Vue 3 + Vite + Element Plus, implementing content management modules for pieces, schools, techniques, and tunings, and integrating permissions, APIs, and data with the Spring Boot backend.
