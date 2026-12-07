# 古琴数字化平台

这是一个面向古琴内容数字化、后台运营管理与用户学习体验的完整项目仓库，包含后端服务、管理后台和用户前台三个部分。

## 项目结构

- `RuoYi-Vue`
  - 后端服务，基于 `Java 8 + Spring Boot + Spring Security + MyBatis + MySQL + Redis`
  - 负责认证授权、内容管理、曲目资料、琴派信息、指法知识、定弦配置等 API 能力
- `RuoYi-Vue3`
  - 管理后台，基于 `Vue 3 + Vite + Element Plus + Pinia`
  - 面向运营与内容管理人员，负责后台数据维护和平台配置
- `musicFront-end`
  - 用户前台，基于 `Vue 3 + Vite + Tailwind CSS + Tone.js`
  - 面向学习者与普通用户，提供谱面识别、编辑转写、知识展示、音频打谱和曲库浏览等功能

## 演示视频

- [`docs/demo/demo-720p.mp4`](docs/demo/demo-720p.mp4)（约 4 分钟，720p，约 5 MB）：从谱面识别、编辑转写到曲库浏览的完整操作演示。

## 仓库说明

本仓库将原先分散的多个子项目统一整理为一个总仓库，方便集中维护、统一展示与整体交付。

## 建议环境

- JDK 8
- Maven 3.6+
- Node.js 18+
- MySQL 5.7+/8.0
- Redis

## 启动参考

### 1. 启动后端

```bash
cd RuoYi-Vue
mvn clean install
mvn --pl ruoyi-admin spring-boot:run
```

### 2. 启动管理后台

```bash
cd RuoYi-Vue3
npm install
npm run dev
```

### 3. 启动用户前台

```bash
cd musicFront-end
npm install
npm run dev
```
