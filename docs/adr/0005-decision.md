# ADR-0005: SQLite for patient cards

Status: Accepted, 28 Dec 2026

## Context

The new scope has patient cards with visits, measurements and photos of both eyes. They must be saved and also deleted completely. There is one computer with the service and a few users.

## Options

| Option | For | Against |
| --- | --- | --- |
| SQLite, one local file | Part of Python, no server, one transaction for one action, easy to delete | One writer at a time, no user rights inside the database |
| PostgreSQL | Many users, rights, backups | One more service to install and protect |
| JSON files and folders | Very simple | No transactions, easy to leave a photo after deletion |

## Decision

SQLite in data/app/patients.db, outside Git. A patient has a code and no name. Photos are inside the database, so deletion of a card removes everything. secure_delete overwrites the deleted data in the file.

## Consequences

The check of one photo still stores nothing. The file is not encrypted, so the disk of the computer must be encrypted and only invented patients are allowed. New columns are added automatically to an old file.
