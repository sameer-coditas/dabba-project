# ADR-0010: Phone OTP for field users; password + MFA for staff
- **Status:** Proposed
- **Date:** 2026-12-17
- **Deciders:** Product & Engineering

## Context
Customers, cooks and riders primarily use phones and may not use email. Ops and finance access sensitive data and can move money.

## Decision
Customers, cooks, riders: phone OTP (rate-limited). Ops/finance: email + password with MFA. Short-lived JWT access tokens and rotating refresh tokens in httpOnly cookies. Role-based access control on every route group.

## Consequences
Low friction for field users; stronger controls for staff. Depends on an SMS/OTP provider and costs per OTP; add abuse protection.

## Alternatives considered
Email/password for everyone: poor fit for cooks and riders. Social login only: not universal.
