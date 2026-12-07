# guqin-app

User-facing app of the Guqin Digitalization Platform. It serves learners and general users with score recognition, editing and transcription, knowledge presentation, audio-to-score generation, and a piece library.

## Overview

This is the frontend application of the Guqin Digitalization Platform, focused on guqin content presentation and an interactive learning experience. It covers assisted reading of jianzipu (guqin tablature), audio analysis, knowledge visualization, and piece browsing.

## Tech stack

- Vue 3
- Vite
- Element Plus
- Vue Router
- Tailwind CSS 4
- Tone.js

## Related repositories

| Repository | Description |
| --- | --- |
| [guqin-backend](https://github.com/jiangyi3265/guqin-backend) | Backend service providing the unified API, permissions, and business data management |
| [guqin-admin](https://github.com/jiangyi3265/guqin-admin) | Admin console for operations and content maintenance |
| [guqin-app](https://github.com/jiangyi3265/guqin-app) | User-facing app for guqin learning, score transcription, and content presentation |

## Quick start

### 1. Prerequisites

- Node.js 20+
- npm 10+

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
npm run build
```

To call the backend APIs, start `guqin-backend` first and make sure the frontend API base URL is configured correctly.

## Resume blurb

A project description you can use on a resume:

> Developed the user-facing app of the Guqin Digitalization Platform, building an interactive frontend with Vue 3 + Vite that delivers score recognition, editing and transcription, knowledge presentation, audio-to-score generation, and a piece library, improving the guqin learning and content digitization experience.
