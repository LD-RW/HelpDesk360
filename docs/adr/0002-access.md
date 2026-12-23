# 0002 — Test identity and restricted data

Accepted · 2026-12-22 UTC

## Context and drivers
A campus outage must leave pilot login independent. No user passwords in the application. Restricted incidents require explicit membership even for managers.

## Options and decision
A role selector is simple but bypasses authentication. Campus federation provides real identity but adds a live dependency. Use a dedicated Keycloak test realm with authorization code flow, signed ID tokens and server sessions. Bind a verified pre-provisioned address to one stable subject. Keep roles and teams in PostgreSQL to enforce current grants on each request. Use one team per pilot agent and a designated security manager with security membership.

## Consequences
Central scopes cover lists, files, mutations, reports and notifications. Requesters without clearance can report an incident but lose read access immediately. Test identities and TLS require provisioning. Account rotation requires controlled rebinding. Limit session duration and use CSRF validation. A shared demo environment must stay isolated.
