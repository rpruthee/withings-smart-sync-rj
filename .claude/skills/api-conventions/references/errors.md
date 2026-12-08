# Error responses

<!-- TEMPLATE: replace with this repo's real error contract. -->

```json
{ "error": { "code": "<<ORDER_NOT_FOUND>>", "message": "<<Human-readable message>>" } }
```

| Status | When |
|---|---|
| 400 | Request failed validation |
| 401 | Not authenticated |
| 403 | Authenticated but not allowed |
| 404 | Resource does not exist |
| 409 | Conflicts with current state |
| 500 | Unexpected; log it, never leak internals |
