# ADR-0007: One-time QR code instead of accounts

Status: Accepted, 28 Dec 2026

## Context

Nurses and doctors can use a phone or a tablet. Without a check anybody in the same network could open the cards.

## Options

| Option | For | Against |
| --- | --- | --- |
| One-time QR code with a role | No passwords, connection in a few seconds, easy to disconnect | The system knows the role and not the person |
| Accounts with passwords | Every action has a name | Registration, password reset and storage of passwords |
| No check, only the local network | Nothing to build | Anybody in the network sees the patients |

## Decision

The computer shows a QR code for one role. The code works once and for 5 minutes, the session lasts 12 hours. Only hashes are kept, and only in memory. Phones are off by default.

## Consequences

After a restart every phone must connect again. There is no list of who changed what. The connection is HTTP without encryption, so it needs an own hotspot. HTTPS and accounts are needed before any real use.
