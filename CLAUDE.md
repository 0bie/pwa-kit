# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Environment Requirements

- **Node:** `^18.0.0 || ^20.0.0 || ^22.0.0 || ^24.0.0`
- **npm:** `^9.0.0 || ^10.0.0 || ^11.0.0`

## Common Commands

```bash
# Install all packages and link them together
npm ci

# Run all tests (linting runs first via pretest hook)
npm test

# Run tests for a single package
cd packages/<package-name> && npm test

# Run a single test file or by name pattern
cd packages/<package-name> && npm test -- path/to/test.test.js
cd packages/<package-name> && npm test -- -t "test name pattern"

# Lint all packages
npm run lint

# Fix linting issues
npm run lint:fix

# Start the retail app dev server
npm start

# Build a specific package
cd packages/<package-name> && npm run build

# E2E tests (Playwright)
npm run test:e2e
npm run test:e2e:a11y
npm run test:e2e:ui   # interactive UI mode
```

## Monorepo Structure

This is a **Lerna-managed monorepo**. All packages live in `packages/` plus an `e2e/` Playwright package.

### Core SDK Packages

| Package | Role |
|---|---|
| `commerce-sdk-react` | React hooks for fetching from Salesforce Commerce Cloud APIs (built on `@tanstack/react-query`) |
| `pwa-kit-react-sdk` | SSR pipeline components and React utilities for isomorphic rendering |
| `pwa-kit-runtime` | Express-based runtime for deploying on Managed Runtime (Salesforce's hosting platform) |
| `pwa-kit-dev` | CLI build tools (`pwa-kit-dev start/build/push/test/lint`), Webpack, Babel, and Jest configs |
| `internal-lib-build` | Internal build tooling for library packages (not apps) in the monorepo |

### App Templates

| Package | Role |
|---|---|
| `template-retail-react-app` | Full retail storefront reference app (Chakra UI, react-intl, MSW) |
| `template-typescript-minimal` | Minimal TypeScript + React starter |
| `template-express-minimal` | Minimal Express app (no React) |
| `template-mrt-reference-app` | Used by Managed Runtime team for platform feature testing |
| `test-commerce-sdk-react` | Integration test / demo app for `commerce-sdk-react` |

### Tools

| Package | Role |
|---|---|
| `pwa-kit-create-app` | Project generator CLI for new PWA Kit projects |
| `pwa-kit-mcp` | MCP server for AI-assisted development |

## Architecture Overview

PWA Kit is a **headless commerce storefront framework** for Salesforce Commerce Cloud. Apps are isomorphic (server-side + client-side React), deployed either to Managed Runtime or self-hosted via Express.

**Data flow:** `commerce-sdk-react` hooks → Salesforce Commerce Cloud APIs (authenticated via SLAS — Shopper Login API Service) → `@tanstack/react-query` cache → React components.

**SSR pipeline:** `pwa-kit-react-sdk` handles the server-side rendering pipeline; `pwa-kit-runtime` provides the Express server that runs on Managed Runtime.

**Build pipeline:** Apps use `pwa-kit-dev` CLI; library packages use `internal-lib-build`. Webpack + Babel with JSX and TypeScript support.

## Key Conventions

### License Headers Required

Every source file must have a BSD-3-Clause license header block comment. ESLint enforces this via `eslint-plugin-header`. When creating new files, add:

```js
/*
 * Copyright (c) 2025, Salesforce, Inc.
 * All rights reserved.
 * SPDX-License-Identifier: BSD-3-Clause
 * For full license text, see the LICENSE file in the repo root or https://opensource.org/licenses/BSD-3-Clause
 */
```

### No Relative Imports in `template-retail-react-app`

All imports within `packages/template-retail-react-app/` must use the full package name (`@salesforce/retail-react-app/...`), never relative paths. This is enforced by ESLint (`no-relative-import-paths` plugin) and is required for the template extensibility system to work — customers override components by replacing named imports.

### Commit Signing

All commits must be GPG-signed. PRs go against the `develop` branch.

### Shared vs. Package-Level Dependencies

Dependencies in the root `package.json` are shared across all packages. Package-specific dependencies go in the individual package's `package.json`. Run `npm ci` from the repo root after pulling changes that modify any `package.json`.

## Testing Patterns (template-retail-react-app)

- Use `renderWithProviders` from `@salesforce/retail-react-app/app/utils/test-utils` (not a custom render)
- Get `user` from the return value: `const {user} = renderWithProviders(...)`
- Import `screen` from `@testing-library/react`; do **not** import `userEvent` directly
- Use existing mock data from `@salesforce/retail-react-app/app/mocks/`
- Use `prependHandlersToServer` or MSW for API mocking
- Include `beforeEach(() => jest.clearAllMocks())` in test suites
- Use `describe` blocks with async/await for user interactions
