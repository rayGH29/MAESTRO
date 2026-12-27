# API and command line

`Api.handle(method, path, body)` returns `(status, body)`.

| Status | Meaning |
|---|---|
| 200 / 201 | success / a record was created |
| 404 | unknown route or `NotFound` |
| 405 | the path exists but not for that method |
| 409 | `Conflict` |
| 422 | `ValidationError`, or a required field is missing |

Error bodies are `{"error": "<message>"}`.

The command line keeps the shop in the JSON file given by `--data`. It prints the result as JSON and returns 0. Expected errors go to stderr as `error: <message>`, return 1 and save nothing.
