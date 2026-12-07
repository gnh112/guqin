# guqin-backend

Backend service of the Guqin Digitalization Platform. It provides the admin console and the user-facing app with APIs for authentication and authorization, content management, piece metadata, school information, technique knowledge, tuning configuration, and more.

## Overview

Built as a secondary development of the RuoYi separated-architecture backend, this project targets guqin content management and digital presentation. It carries the back-office administration, business data maintenance, file upload, permission control, and core system capabilities.

## Tech stack

- Java 8
- Spring Boot 2.5
- Spring Security
- JWT
- MyBatis
- MySQL
- Redis
- Maven
- RuoYi

## Related repositories

| Repository | Description |
| --- | --- |
| [guqin-backend](https://github.com/jiangyi3265/guqin-backend) | Backend service providing the unified API, permissions, and business data management |
| [guqin-admin](https://github.com/jiangyi3265/guqin-admin) | Admin console for operations and content maintenance |
| [guqin-app](https://github.com/jiangyi3265/guqin-app) | User-facing app for guqin learning, score transcription, and content presentation |

## Quick start

### 1. Prerequisites

- JDK 8
- Maven 3.6+
- MySQL 5.7+/8.0
- Redis

### 2. Initialize the database

- Import the scripts under the `sql` directory
- Adjust `ruoyi-admin/src/main/resources/application-druid.yml` for your local environment
- Adjust `ruoyi-admin/src/main/resources/application.yml` as needed

### 3. Start the project

```bash
mvn clean install
mvn --pl ruoyi-admin spring-boot:run
```

Once the backend service is running, you can integrate it with `guqin-admin` and `guqin-app`.

## Resume blurb

A project description you can use on a resume:

> Developed the backend service of the Guqin Digitalization Platform, building the authentication layer and business middle platform with Spring Boot + Spring Security + MyBatis, and delivering core modules for pieces, schools, techniques, and tunings that provide a unified API for the admin console and the user-facing app.
