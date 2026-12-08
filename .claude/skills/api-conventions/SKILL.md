---
name: api-conventions
description: Conventions for adding or changing <<HTTP API endpoints>> in this repo. Use when creating routes, handlers, request validation, or error responses. Not for frontend work.
---
# API conventions

<!-- TEMPLATE: this is an example *reference* skill (model-invoked when relevant).
     Rename it to your domain, fill in the placeholders, or delete it. -->

- Route files: `<<src/routes/<resource>.ts>>`; one resource per file.
- Validate input with <<zod schemas in src/schemas/>>.
- Error shape and status codes: see `references/errors.md`.
- Full worked example: see `references/example-endpoint.md`.
