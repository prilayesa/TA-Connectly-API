# Connectly API

A Django REST Framework-based social media platform API featuring posts, comments, likes, Google OAuth authentication, and an advanced news feed with pagination, filtering, and search.

## Table of Contents

- [Project Overview](#project-overview)
- [Features](#features)
- [Tech Stack](#tech-stack)
- [Installation / Setup](#installation--setup)
- [Project Structure](#project-structure)
- [Directory Guide](#directory-guide)
- [Where to Find Specific Implementations](#where-to-find-specific-implementations)
- [Usage](#usage)
- [Documentation](#documentation)
- [Additional Notes](#additional-notes)

## Project Overview

Connectly API is a REST API for a social media-style platform. It provides **posts** (text, image, video), **comments**, **likes**, **token-based and Google OAuth authentication**, and a **news feed** with pagination, filtering, sorting, and search. The API is backend-only (no UI); clients use the HTTP API to create users, publish posts, and consume the feed.

## Features

- **Posts**: Create, read, update posts with support for text, image, and video types
- **Comments**: Add and retrieve comments on posts
- **Likes**: Like posts (idempotent; unique constraint per user/post)
- **News feed**: Pagination (page size 1–50), filtering (post type, author, date range), search (title and content), sorting (`created_at` or `likes_count`)
- **Authentication**: DRF token auth and Google OAuth (`id_token`); optional verification via `GOOGLE_OAUTH_CLIENT_ID`
- **RBAC**: `UserProfile.role` (`admin`, `user`, `guest`); only **admin** may `DELETE` posts or comments
- **Privacy**: Posts are `public` or `private`; private posts are visible only to the author (and admins) on feed and detail
- **Performance**: `GET /posts/feed/` uses pagination, ORM annotations (`select_related` / `prefetch_related`), and Django cache (versioned keys; invalidated on writes)

## Tech Stack

- **Backend**: Django 6.x, Django REST Framework
- **Python**: 3.12+
- **Database**: SQLite (development)
- **Authentication**: `django-allauth`, `PyJWT`, `google-auth-oauthlib`, `rest_framework.authtoken`

## Installation / Setup

### Prerequisites

- Python 3.12 or higher
- pip

### Steps

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd IPT-main
   ```
2. **Go to the Django project**
   ```bash
   cd connectly_project
   ```
3. **Create and activate a virtual environment**
   ```bash
   python3 -m venv venv
   source venv/bin/activate   # Windows: venv\Scripts\activate
   ```
4. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```
5. **Run migrations**
   ```bash
   python manage.py migrate
   ```
6. **Optional: create a superuser**
   ```bash
   python manage.py createsuperuser
   ```
7. **Start the development server**
   ```bash
   python manage.py runserver
   ```

API base URL: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)

For production, configure environment variables (e.g. `SECRET_KEY`, `DEBUG`, `GOOGLE_OAUTH_CLIENT_ID`) and use a production database and HTTPS.

## Project Structure

```text
project-root/
├── connectly_project/            # Django application root
│   ├── connectly_project/        # Project package (settings, root URLs)
│   │   ├── settings.py
│   │   ├── urls.py
│   │   ├── wsgi.py
│   │   └── asgi.py
│   ├── posts/                    # Main application
│   │   ├── models.py
│   │   ├── views.py
│   │   ├── serializers.py
│   │   ├── urls.py
│   │   ├── permissions.py
│   │   ├── google_oauth.py
│   │   ├── tests.py
│   │   └── migrations/
│   ├── factories/
│   │   └── post_factory.py
│   ├── singletons/
│   │   ├── logger_singleton.py
│   │   └── config_manager.py
│   ├── docs/                     # Optional: extended markdown docs (add as needed)
│   ├── manage.py
│   ├── requirements.txt
│   ├── postman_connectly_collection.json
│   ├── generate_postman_collection.py
│   └── postman_*.json            # Legacy / extra Postman samples
├── README.md
├── LICENSE
└── make_certs.py
```

- **connectly_project/connectly_project/** — Django project configuration: settings, root URL wiring, WSGI/ASGI.
- **connectly_project/posts/** — Core app: models, views, serializers, URL routes, permissions, OAuth view, tests.
- **connectly_project/factories/** — Factory pattern for generating post data (e.g. testing).
- **connectly_project/singletons/** — Shared utilities (logger, config manager).

There is no UI layer; this is an API-only project.

## Directory Guide

| What you need                  | Where to look                                     |
| ------------------------------ | ------------------------------------------------- |
| Core API and business logic    | `connectly_project/posts/views.py`                |
| Google OAuth login             | `connectly_project/posts/google_oauth.py`         |
| API routes (app)               | `connectly_project/posts/urls.py`                 |
| Root URL configuration         | `connectly_project/connectly_project/urls.py`     |
| Configuration (settings)       | `connectly_project/connectly_project/settings.py` |
| Database models / schema       | `connectly_project/posts/models.py`               |
| Request/response serialization | `connectly_project/posts/serializers.py`          |
| Permission rules               | `connectly_project/posts/permissions.py`          |
| Tests                          | `connectly_project/posts/tests.py`                |
| Migrations                     | `connectly_project/posts/migrations/`             |

## Where to Find Specific Implementations

- **Authentication**
  - Token login: `posts/views.verify_password` (login endpoint)
  - Google OAuth: `posts/google_oauth.GoogleOAuthLoginView` (`POST` with `id_token`)
  - Token check: `posts/views.ProtectedView`
- **Business logic**
  - Posts CRUD, likes, comments, and feed: `posts/views.py` (e.g. `PostListCreate`, `PostDetailView`, `LikePostView`, `CommentCreateView`, `FeedView`). Feed filtering, sorting, and pagination are in `FeedView`.
- **API endpoints**
  - App routes: `posts/urls.py`
  - Root include: `connectly_project/connectly_project/urls.py` (prefix `posts/`)
- **Database interaction**
  - Models: `posts/models.py` (`Post`, `Comment`, `Like`, `UserProfile`; `User` from Django)
  - Query/annotation logic: `posts/views.py` (`annotate`, `select_related`, `prefetch_related` for feed optimizations)

## Usage

### Quick start

1. Create a user: `POST /posts/users/` with `username`, `email`, `password`
2. Login: `POST /posts/login/` with `username`, `password` (returns token)
3. Create a post: `POST /posts/posts/` with `Authorization: Token <token>` and body (`title`, `content`, `post_type`, etc.)
4. Get feed: `GET /posts/feed/`

### API endpoints (summary)

| Group            | Method           | Path                                                       |
| ---------------- | ---------------- | ---------------------------------------------------------- |
| **Auth**         | POST             | `/posts/users/` — register                                 |
|                  | POST             | `/posts/login/` — token login                              |
|                  | POST             | `/posts/auth/google/login/` — Google OAuth                 |
|                  | GET              | `/posts/protected/` — verify token                         |
| **Users**        | GET              | `/posts/users/` — list users                               |
| **Posts**        | GET, POST        | `/posts/posts/` — list (privacy-filtered), create (auth)   |
|                  | GET, PUT, DELETE | `/posts/posts/{id}/` — detail, update; **delete (admin)**  |
| **Interactions** | POST             | `/posts/posts/{id}/like/` — like                           |
|                  | POST             | `/posts/posts/{id}/comment/` — comment                     |
|                  | GET              | `/posts/posts/{id}/comments/` — list comments              |
|                  | DELETE           | `/posts/comments/{id}/` — **delete comment (admin)**       |
|                  | GET              | `/posts/comments/` — list all comments                     |
| **Feed**         | GET              | `/posts/feed/` — paginated feed                            |
| **Other**        | POST             | `/posts/factory/` — create test posts (auth)               |

### News feed (`GET /posts/feed/`)

Public endpoint (no authentication required). Common query parameters:

| Parameter   | Type   | Default    | Description                                                     |
| ----------- | ------ | ---------- | --------------------------------------------------------------- |
| `page`      | int    | 1          | Page number                                                     |
| `page_size` | int    | 10         | Items per page (max 50)                                         |
| `post_type` | string | —          | Filter: `text`, `image`, `video` (comma-separated for multiple) |
| `author_id` | int    | —          | Filter by author ID                                             |
| `date_from` | date   | —          | From date (`YYYY-MM-DD`)                                        |
| `date_to`   | date   | —          | To date (`YYYY-MM-DD`)                                          |
| `search`    | string | —          | Search in title and content                                     |
| `sort_by`   | string | created_at | `created_at` or `likes_count`                                   |

Response includes `count`, `page`, `page_size`, `total_pages`, `next`, `previous`, and `results`. Each item includes `privacy` plus `id`, `title`, `content`, `post_type`, `author`, `created_at`, `likes_count`, `comments_count`, `user_liked`. Anonymous users see **public** posts only; authenticated users also see their **own private** posts. Responses are cached per query string and user (TTL ~120s); creating/updating posts, likes, or comments bumps a global cache version so clients see fresh data.

### Google OAuth (`POST /posts/auth/google/login/`)

Send JSON body with `id_token` (JWT from Google). Success response includes `token`, `user` (`id`, `username`, `email`, `role`), and `created`. If `GOOGLE_OAUTH_CLIENT_ID` is set (and `google-auth` is installed), the token is verified with Google; otherwise the JWT payload is decoded only (suitable for local/tests).

## Access Control Flow

```mermaid
flowchart TD
  req[HTTP_request]
  auth{Authenticated_with_Token}
  rbac{RBAC_sensitive_op}
  admin{role_admin_or_staff}
  priv{Post_privacy}
  owner{Author_or_admin}
  allow[Allow]
  deny403[403_Forbidden]
  deny404[404_Not_found]
  req --> auth
  auth -->|DELETE_post_or_comment| rbac
  rbac --> admin
  admin -->|yes| allow
  admin -->|no| deny403
  auth -->|GET_feed_or_list| priv
  priv -->|public| allow
  priv -->|private| owner
  owner -->|yes| allow
  owner -->|no| deny404
```

## CRUD and Performance Flow

```mermaid
flowchart LR
  client[Client]
  api[Django_DRF]
  cacheLayer[Cache_LocMem]
  orm[Django_ORM]
  db[(SQLite)]
  client --> api
  api -->|GET_feed| cacheLayer
  cacheLayer -->|miss| orm
  orm --> db
  cacheLayer -->|hit| client
  orm -->|select_related_prefetch_annotate| db
  api -->|POST_PUT_DELETE| orm
  orm -->|bump_feed_version| cacheLayer
```

## System Architecture

```mermaid
flowchart TB
  subgraph clients [Clients]
    web[Web_or_Postman]
  end
  subgraph django [Django]
    drf[DRF_APIViews]
    auth[TokenAuth_GoogleOAuth]
    perm[RBAC_Privacy_helpers]
  end
  subgraph data [Data]
    sqlite[(SQLite)]
    locmem[LocMem_cache]
  end
  web --> drf
  drf --> auth
  drf --> perm
  drf --> sqlite
  drf --> locmem
```

## Documentation

- **This README** — Setup, endpoint summary, feed query parameters, OAuth notes, and architecture diagrams.
- **Postman** — Import [`connectly_project/postman_connectly_collection.json`](connectly_project/postman_connectly_collection.json). It covers registration, login, Google OAuth, users, posts (including privacy), feed pagination and filters, likes/comments, RBAC/privacy checks, and error cases. Set collection variable `baseUrl` to `http://127.0.0.1:8000` for local use. Regenerate the JSON after editing the generator:

  ```bash
  cd connectly_project
  python generate_postman_collection.py > postman_connectly_collection.json
  ```

  Older samples (`postman_unified_collection.json`, other `postman_*.json`) may still be present for reference.

- **Automated tests**

  ```bash
  cd connectly_project
  python manage.py test
  ```

  Posts app only:

  ```bash
  python manage.py test posts.tests
  ```

  The suite covers likes/comments, Google OAuth (including `role` in the user payload), feed pagination and filters, privacy rules, admin-only deletes, and feed cache versioning.

- **Optional extended docs** — You can add course or internal write-ups under `connectly_project/docs/`, for example: `DELIVERABLES.md`, `GOOGLE_OAUTH_DOCUMENTATION.md`, `IMPLEMENTATION_SUMMARY.md`, `TEST_RESULTS_REPORT.md`, `POSTMAN_TESTING_GUIDE.md`, `NEWS_FEED_PLAN.md`, `NEWS_FEED_DOCUMENTATION.md`. That folder is not required for the API to run.

## Additional Notes

- **License**: MIT — see [LICENSE](LICENSE).
- **Production**: Set `DEBUG=False`, use a production database, keep secrets in environment variables, and enforce HTTPS.

**AI disclosure:** AI tools were used as assistive tooling for portions of code and documentation; all outputs were reviewed and edited by developers.
# TA-Connectly-API
