# Guqin Digitalization Platform

A complete repository for digitizing guqin content, running back-office operations, and supporting the learner experience. It consists of three parts: a backend service, an admin console, and a user-facing frontend.

## Project structure

- `RuoYi-Vue`
  - Backend service built on `Java 8 + Spring Boot + Spring Security + MyBatis + MySQL + Redis`
  - Provides APIs for authentication and authorization, content management, piece metadata, school information, technique knowledge, tuning configuration, and more
- `RuoYi-Vue3`
  - Admin console built on `Vue 3 + Vite + Element Plus + Pinia`
  - Used by operations and content staff to maintain back-office data and platform configuration
- `musicFront-end`
  - User-facing frontend built on `Vue 3 + Vite + Tailwind CSS + Tone.js`
  - Gives learners and general users score recognition, editing and transcription, knowledge browsing, audio-to-score generation, and a piece library

## Demo video

- [`docs/demo/demo-720p.mp4`](docs/demo/demo-720p.mp4) (about 4 minutes, 720p, ~6 MB): a full walkthrough covering score recognition, editing and transcription, and browsing the piece library.

## Requirements

- JDK 8
- Maven 3.6+
- Node.js 18+
- MySQL 5.7+/8.0
- Redis

## Getting started

### 1. Start the backend

```bash
cd RuoYi-Vue
mvn clean install
mvn --pl ruoyi-admin spring-boot:run
```

### 2. Start the admin console

```bash
cd RuoYi-Vue3
npm install
npm run dev
```

### 3. Start the user frontend

```bash
cd musicFront-end
npm install
npm run dev
```
