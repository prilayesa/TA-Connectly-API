#!/usr/bin/env python3
"""Emit Postman Collection v2.1 JSON for Connectly API. Run: python generate_postman_collection.py > postman_connectly_collection.json"""
import json
import sys
from urllib.parse import urlencode


def hdr_json():
    return [{"key": "Content-Type", "value": "application/json"}]


def auth_token(tvar="token"):
    return [{"key": "Authorization", "value": f"Token {{{{{tvar}}}}}"}]


def url(path_parts, query=None):
    # Callers may pass a trailing ""; normalize so Postman `path` has at most one trailing "".
    parts = list(path_parts)
    while parts and parts[-1] == "":
        parts.pop()
    path_joined = "/".join(parts).rstrip("/")
    raw = "{{baseUrl}}/" + path_joined + "/"
    if query:
        qstr = urlencode(query)
        raw = raw.rstrip("/") + "/?" + qstr
    path_for_postman = parts + [""] if parts else []
    u = {
        "raw": raw,
        "host": ["{{baseUrl}}"],
        "path": path_for_postman,
    }
    if query:
        u["query"] = [{"key": k, "value": v} for k, v in query.items()]
    return u


def req(method, path_parts, body=None, headers=None, query=None):
    r = {"method": method, "header": headers or [], "url": url(path_parts, query)}
    if body is not None:
        r["body"] = {"mode": "raw", "raw": body}
    return r


def item(name, request, description="", test_script=None):
    o = {
        "name": name,
        "request": {**request, "description": description},
        "response": [],
    }
    if test_script:
        o["event"] = [
            {
                "listen": "test",
                "script": {"exec": test_script.split("\n"), "type": "text/javascript"},
            }
        ]
    return o


def folder(name, description, items):
    return {"name": name, "description": description, "item": items}


# Test scripts (Postman Sandbox)
SAVE_TOKEN = """if (pm.response.code === 200) {
    const j = pm.response.json();
    if (j.token) { pm.collectionVariables.set('token', j.token); }
    if (j.id) { pm.collectionVariables.set('userId', String(j.id)); }
    if (j.role) { pm.expect(j.role).to.be.a('string'); }
}"""

SAVE_TOKEN_USER2 = """if (pm.response.code === 200) {
    const j = pm.response.json();
    if (j.token) { pm.collectionVariables.set('tokenUser2', j.token); }
    if (j.id) { pm.collectionVariables.set('userId2', String(j.id)); }
}"""

SAVE_TOKEN_ADMIN = """if (pm.response.code === 200) {
    const j = pm.response.json();
    if (j.token) { pm.collectionVariables.set('tokenAdmin', j.token); }
}"""

SAVE_POST_ID = """if (pm.response.code === 201) {
    const j = pm.response.json();
    if (j.id) { pm.collectionVariables.set('postId', String(j.id)); }
}"""

SAVE_POST_PRIVATE = """if (pm.response.code === 201) {
    const j = pm.response.json();
    if (j.id) { pm.collectionVariables.set('postIdPrivate', String(j.id)); }
}"""

SAVE_COMMENT_ID = """if (pm.response.code === 201) {
    const j = pm.response.json();
    if (j.id) { pm.collectionVariables.set('commentId', String(j.id)); }
}"""

SAVE_USER_REG = """if (pm.response.code === 201) {
    const j = pm.response.json();
    if (j.id) { pm.collectionVariables.set('userId', String(j.id)); }
    if (j.role !== 'user') { console.warn('Expected role user, got', j.role); }
}"""

INFO_DESC = """# Connectly API — Postman collection

**Base URL:** `{{baseUrl}}` (default `http://127.0.0.1:8000`)

## Before you start
1. `cd connectly_project` and run `python manage.py migrate` then `python manage.py runserver`.
2. Run folders **01 → 03 → 04** in order on a fresh DB (or adjust variable values).
3. **Google OAuth:** without `GOOGLE_OAUTH_CLIENT_ID` in the environment, the API decodes the JWT only (use `{{mockIdToken}}`). For production verification, set that env var to your OAuth Web Client ID.
4. **Admin / RBAC (folder 06):** create an admin user first, e.g. `python manage.py shell`:
   `from django.contrib.auth import get_user_model; from posts.models import UserProfile; u=get_user_model().objects.create_user('adminuser','admin@example.com','adminpass'); UserProfile.objects.filter(user=u).update(role='admin')`
   Then set collection variables `usernameAdmin` / `passwordAdmin` and run **Login as admin**.

## Variables
`token`, `tokenUser2`, `tokenAdmin`, `userId`, `postId`, `postIdPrivate`, `commentId` are set automatically by tests where noted.
"""


def build():
    collection = {
        "info": {
            "_postman_id": "a1b2c3d4-e5f6-4789-a012-3456789abcde",
            "name": "Connectly API — Complete (Auth, Posts, Feed, RBAC)",
            "description": INFO_DESC,
            "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
        },
        "variable": [
            {"key": "baseUrl", "value": "http://127.0.0.1:8000", "type": "string"},
            {"key": "username", "value": "connectly_demo", "type": "string"},
            {"key": "password", "value": "demoPass123", "type": "string"},
            {"key": "username2", "value": "connectly_demo2", "type": "string"},
            {"key": "password2", "value": "demoPass456", "type": "string"},
            {"key": "usernameAdmin", "value": "adminuser", "type": "string"},
            {"key": "passwordAdmin", "value": "adminpass", "type": "string"},
            {"key": "token", "value": "", "type": "string"},
            {"key": "tokenUser2", "value": "", "type": "string"},
            {"key": "tokenAdmin", "value": "", "type": "string"},
            {"key": "userId", "value": "", "type": "string"},
            {"key": "userId2", "value": "", "type": "string"},
            {"key": "postId", "value": "", "type": "string"},
            {"key": "postIdPrivate", "value": "", "type": "string"},
            {"key": "commentId", "value": "", "type": "string"},
            {
                "key": "mockIdToken",
                "value": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJodHRwczovL2FjY291bnRzLmdvb2dsZS5jb20iLCJzdWIiOiIxMjM0NTY3ODkiLCJlbWFpbCI6Imdvb2dsZWRlbW9AZ21haWwuY29tIiwibmFtZSI6IkRlbW8gVXNlciIsImVtYWlsX3ZlcmlmaWVkIjp0cnVlLCJhdWQiOiJZT1VSX0dPT0dMRV9DTElFTlRfSUQiLCJpYXQiOjEyMzQ1Njc4OTAsImV4cCI6OTk5OTk5OTk5OX0.fake",
                "type": "string",
            },
        ],
        "item": [],
    }

    f01 = folder(
        "01 - Setup and authentication",
        "Register users, log in, optional Google OAuth, verify token.",
        [
            item(
                "1.1 Register user (primary)",
                req(
                    "POST",
                    ["posts", "users", ""],
                    json.dumps(
                        {
                            "username": "{{username}}",
                            "email": "{{username}}@example.com",
                            "password": "{{password}}",
                        },
                        indent=2,
                    ),
                    hdr_json(),
                ),
                "Creates a Django user with a hashed password. Saves `userId` and expects `role`: user.",
                SAVE_USER_REG,
            ),
            item(
                "1.2 Login (password)",
                req(
                    "POST",
                    ["posts", "login", ""],
                    json.dumps(
                        {"username": "{{username}}", "password": "{{password}}"}, indent=2
                    ),
                    hdr_json(),
                ),
                "Returns `token`, `id`, `email`, `role`. Saves `token`.",
                SAVE_TOKEN,
            ),
            item(
                "1.3 Register second user",
                req(
                    "POST",
                    ["posts", "users", ""],
                    json.dumps(
                        {
                            "username": "{{username2}}",
                            "email": "{{username2}}@example.com",
                            "password": "{{password2}}",
                        },
                        indent=2,
                    ),
                    hdr_json(),
                ),
                "Used for privacy tests (folder 06). Saves `userId2` on success.",
                """if (pm.response.code === 201) {
    const j = pm.response.json();
    if (j.id) { pm.collectionVariables.set('userId2', String(j.id)); }
}""",
            ),
            item(
                "1.4 Login as user 2",
                req(
                    "POST",
                    ["posts", "login", ""],
                    json.dumps(
                        {"username": "{{username2}}", "password": "{{password2}}"},
                        indent=2,
                    ),
                    hdr_json(),
                ),
                "Saves `tokenUser2`.",
                SAVE_TOKEN_USER2,
            ),
            item(
                "1.5 Google OAuth (mock id_token)",
                req(
                    "POST",
                    ["posts", "auth", "google", "login", ""],
                    json.dumps({"id_token": "{{mockIdToken}}"}, indent=2),
                    hdr_json(),
                ),
                "Overwrites `token` with OAuth token. Uses unsigned JWT if GOOGLE_OAUTH_CLIENT_ID is unset.",
                """if (pm.response.code === 200) {
    const j = pm.response.json();
    if (j.token) { pm.collectionVariables.set('token', j.token); }
    if (j.user && j.user.id) { pm.collectionVariables.set('userId', String(j.user.id)); }
}""",
            ),
            item(
                "1.6 Verify token (protected)",
                req("GET", ["posts", "protected", ""], headers=auth_token("token")),
                "Should return 200 `Authenticated!` when `token` is set.",
            ),
        ],
    )

    f02 = folder(
        "02 - Users",
        "List accounts.",
        [
            item(
                "2.1 List all users",
                req("GET", ["posts", "users", ""]),
                "Returns username, email, role for each user.",
            ),
        ],
    )

    body_text_post = json.dumps(
        {
            "title": "Hello Connectly",
            "content": "My first public post",
            "post_type": "text",
            "metadata": {},
            "privacy": "public",
        },
        indent=2,
    )
    body_image_post = json.dumps(
        {
            "title": "Image post",
            "content": "Picture",
            "post_type": "image",
            "metadata": {"file_size": 102400},
            "privacy": "public",
        },
        indent=2,
    )
    body_private_post = json.dumps(
        {
            "title": "Private note",
            "content": "Only me and admins",
            "post_type": "text",
            "metadata": {},
            "privacy": "private",
        },
        indent=2,
    )
    body_factory = json.dumps(
        {
            "post_type": "video",
            "title": "Factory video",
            "content": "Clip",
            "metadata": {"duration": 120},
            "privacy": "public",
        },
        indent=2,
    )

    f03 = folder(
        "03 - Posts",
        "Create, list, read, update, delete (delete requires admin). Use `token` from user 1 unless noted.",
        [
            item(
                "3.1 Create post (text)",
                req(
                    "POST",
                    ["posts", "posts", ""],
                    body_text_post,
                    hdr_json() + auth_token(),
                ),
                "Requires auth. Saves `postId`.",
                SAVE_POST_ID,
            ),
            item(
                "3.2 Create post (image + metadata)",
                req(
                    "POST",
                    ["posts", "posts", ""],
                    body_image_post,
                    hdr_json() + auth_token(),
                ),
                "Image posts require `file_size` in metadata.",
            ),
            item(
                "3.3 Create post (private)",
                req(
                    "POST",
                    ["posts", "posts", ""],
                    body_private_post,
                    hdr_json() + auth_token(),
                ),
                "Saves `postIdPrivate` for privacy tests.",
                SAVE_POST_PRIVATE,
            ),
            item(
                "3.4 Create post (factory endpoint)",
                req(
                    "POST",
                    ["posts", "factory", ""],
                    body_factory,
                    hdr_json() + auth_token(),
                ),
                "Alternative factory route; returns `post_id` only (not full serializer).",
            ),
            item(
                "3.5 List posts (privacy-filtered)",
                req("GET", ["posts", "posts", ""]),
                "Unauthenticated: public only. With `Authorization`: public + your private.",
            ),
            item(
                "3.6 List posts as authenticated user",
                req("GET", ["posts", "posts", ""], headers=auth_token()),
                "Include your private posts in the list.",
            ),
            item(
                "3.7 Get post detail",
                req("GET", ["posts", "posts", "{{postId}}", ""]),
                "No auth required for public posts.",
            ),
            item(
                "3.8 Update post (author)",
                req(
                    "PUT",
                    ["posts", "posts", "{{postId}}", ""],
                    json.dumps({"content": "Updated via Postman"}, indent=2),
                    hdr_json() + auth_token(),
                ),
                "Author or admin can update.",
            ),
            item(
                "3.9 Delete post (admin only)",
                req(
                    "DELETE",
                    ["posts", "posts", "{{postId}}", ""],
                    headers=auth_token("tokenAdmin"),
                ),
                "Set `tokenAdmin` after creating an admin user (see collection description). Expect 204.",
            ),
        ],
    )

    f04 = folder(
        "04 - News feed",
        "Pagination, filters, search, sort. Public feed is cached per query + user.",
        [
            item(
                "4.1 Feed — default",
                req("GET", ["posts", "feed", ""]),
                "page=1, page_size=10 by default.",
            ),
            item(
                "4.2 Feed — pagination page 1",
                req(
                    "GET",
                    ["posts", "feed", ""],
                    query={"page": "1", "page_size": "2", "sort_by": "created_at"},
                ),
                "Two items per page.",
            ),
            item(
                "4.3 Feed — pagination page 2",
                req(
                    "GET",
                    ["posts", "feed", ""],
                    query={"page": "2", "page_size": "2", "sort_by": "created_at"},
                ),
                "Use when total posts > 2.",
            ),
            item(
                "4.4 Feed — filter post_type",
                req(
                    "GET",
                    ["posts", "feed", ""],
                    query={"post_type": "text"},
                ),
                "",
            ),
            item(
                "4.5 Feed — filter author_id",
                req(
                    "GET",
                    ["posts", "feed", ""],
                    query={"author_id": "{{userId}}"},
                ),
                "Replace with real user id if empty.",
            ),
            item(
                "4.6 Feed — date range",
                req(
                    "GET",
                    ["posts", "feed", ""],
                    query={"date_from": "2020-01-01", "date_to": "2030-12-31"},
                ),
                "",
            ),
            item(
                "4.7 Feed — search",
                req(
                    "GET",
                    ["posts", "feed", ""],
                    query={"search": "Connectly"},
                ),
                "",
            ),
            item(
                "4.8 Feed — sort by likes_count",
                req(
                    "GET",
                    ["posts", "feed", ""],
                    query={"sort_by": "likes_count", "page_size": "10"},
                ),
                "",
            ),
            item(
                "4.9 Feed — combined",
                req(
                    "GET",
                    ["posts", "feed", ""],
                    query={
                        "post_type": "text,video",
                        "sort_by": "created_at",
                        "page": "1",
                        "page_size": "5",
                    },
                ),
                "",
            ),
            item(
                "4.10 Feed — authenticated (see own private)",
                req(
                    "GET",
                    ["posts", "feed", ""],
                    headers=auth_token(),
                ),
                "Private posts you authored appear in results.",
            ),
        ],
    )

    f05 = folder(
        "05 - Likes and comments",
        "Uses `postId` from folder 03.",
        [
            item(
                "5.1 Like post",
                req(
                    "POST",
                    ["posts", "posts", "{{postId}}", "like", ""],
                    headers=auth_token(),
                ),
                "Use `token` or `tokenUser2`. Idempotent second call returns 200.",
            ),
            item(
                "5.2 Comment on post",
                req(
                    "POST",
                    ["posts", "posts", "{{postId}}", "comment", ""],
                    json.dumps({"text": "Great post!"}, indent=2),
                    hdr_json() + auth_token(),
                ),
                "Saves `commentId` on 201.",
                SAVE_COMMENT_ID,
            ),
            item(
                "5.3 List comments for post",
                req("GET", ["posts", "posts", "{{postId}}", "comments", ""]),
                "Public if post is public.",
            ),
            item(
                "5.4 List all comments",
                req("GET", ["posts", "comments", ""]),
                "All comments in DB.",
            ),
            item(
                "5.5 Delete comment (admin)",
                req(
                    "DELETE",
                    ["posts", "comments", "{{commentId}}", ""],
                    headers=auth_token("tokenAdmin"),
                ),
                "Requires admin `tokenAdmin`. Expect 204.",
            ),
        ],
    )

    f06 = folder(
        "06 - RBAC and privacy",
        "Run 1.3–1.4 first for user2. Create private post (3.3) as user1, then re-login user1 (1.2) so `token` is user1.",
        [
            item(
                "6.1 Login as admin",
                req(
                    "POST",
                    ["posts", "login", ""],
                    json.dumps(
                        {
                            "username": "{{usernameAdmin}}",
                            "password": "{{passwordAdmin}}",
                        },
                        indent=2,
                    ),
                    hdr_json(),
                ),
                "Create admin user via shell first (see collection description). Saves `tokenAdmin`.",
                SAVE_TOKEN_ADMIN,
            ),
            item(
                "6.2 Login as normal user (user1)",
                req(
                    "POST",
                    ["posts", "login", ""],
                    json.dumps(
                        {"username": "{{username}}", "password": "{{password}}"},
                        indent=2,
                    ),
                    hdr_json(),
                ),
                "Restores `token` for non-admin tests.",
                SAVE_TOKEN,
            ),
            item(
                "6.3 Delete post as non-admin (expect 403)",
                req(
                    "DELETE",
                    ["posts", "posts", "{{postId}}", ""],
                    headers=auth_token(),
                ),
                "Use a `postId` you do not own or any post as non-admin — API allows DELETE only for admin.",
            ),
            item(
                "6.4 Get private post as other user (expect 404)",
                req(
                    "GET",
                    ["posts", "posts", "{{postIdPrivate}}", ""],
                    headers=auth_token("tokenUser2"),
                ),
                "User 2 must not see user1 private post.",
            ),
        ],
    )

    f07 = folder(
        "07 - Errors and edge cases",
        "",
        [
            item(
                "7.1 Login invalid password",
                req(
                    "POST",
                    ["posts", "login", ""],
                    json.dumps(
                        {"username": "{{username}}", "password": "wrongpassword"},
                        indent=2,
                    ),
                    hdr_json(),
                ),
                "Expect 401.",
            ),
            item(
                "7.2 Protected without token",
                req("GET", ["posts", "protected", ""]),
                "Expect 401 or 403 from DRF.",
            ),
            item(
                "7.3 Create post without auth",
                req(
                    "POST",
                    ["posts", "posts", ""],
                    body_text_post,
                    hdr_json(),
                ),
                "Expect 401.",
            ),
            item(
                "7.4 Get non-existent post",
                req("GET", ["posts", "posts", "999999", ""]),
                "Expect 404.",
            ),
            item(
                "7.5 Comment on missing post",
                req(
                    "POST",
                    ["posts", "posts", "999999", "comment", ""],
                    json.dumps({"text": "x"}, indent=2),
                    hdr_json() + auth_token(),
                ),
                "Expect 404 error key.",
            ),
            item(
                "7.6 Feed invalid page",
                req(
                    "GET",
                    ["posts", "feed", ""],
                    query={"page": "-1"},
                ),
                "Expect 400.",
            ),
            item(
                "7.7 Feed invalid page_size",
                req(
                    "GET",
                    ["posts", "feed", ""],
                    query={"page_size": "100"},
                ),
                "Expect 400 (max 50).",
            ),
            item(
                "7.8 OAuth missing id_token",
                req(
                    "POST",
                    ["posts", "auth", "google", "login", ""],
                    json.dumps({}, indent=2),
                    hdr_json(),
                ),
                "Expect 400.",
            ),
        ],
    )

    collection["item"] = [f01, f02, f03, f04, f05, f06, f07]
    return collection


def main():
    data = build()
    json.dump(data, sys.stdout, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
