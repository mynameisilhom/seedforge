# SeedForge

**One command to fill your database with realistic test data.**

SeedForge connects to your database, reads the schema (tables, columns, foreign keys, constraints), and generates realistic, FK-valid data — no code, no config, no seed scripts.

```bash
pip install seedforge
seedforge connect postgresql://user:pass@localhost/mydb
seedforge generate --rows 1000
# Done. 40 tables filled in 3 seconds.
```

## Why not Faker?

| | Faker | SeedForge |
|---|---|---|
| Reads DB schema | No | Yes |
| FK integrity | Manual | Automatic |
| UNIQUE / ENUM / CHECK | Manual | Automatic |
| Insert order | Manual | Topological sort |
| Insert into DB | Write your own | One command |
| Schema changed? | Rewrite script | Re-run |
| Code required | Yes, lots | None |

**Faker generates values. SeedForge fills databases.**

## Installation

```bash
pip install seedforge
```

## Quick Start

### 1. Connect

```bash
seedforge connect postgresql://user:pass@localhost:5432/mydb
```

Saves the connection to `.seedforge.yaml` so you don't have to type it again.

### 2. Inspect

```bash
seedforge inspect
```

Shows all tables, columns, types, foreign keys, and insertion order:

```
Found 18 tables (insertion order):

         1. users
┏━━━━━━━━━━━━┳━━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━┓
┃ Column     ┃ Type      ┃ Nullable ┃ FK →  ┃
┡━━━━━━━━━━━━╇━━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━┩
│ id         │ serial    │ NO       │       │
│ email      │ varchar   │ NO       │       │
│ name       │ varchar   │ YES      │       │
└────────────┴───────────┴──────────┴───────┘

             2. orders
┏━━━━━━━━━━━━┳━━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━━━━┓
┃ Column     ┃ Type      ┃ Nullable ┃ FK →       ┃
┡━━━━━━━━━━━━╇━━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━━━━┩
│ id         │ serial    │ NO       │            │
│ user_id    │ integer   │ NO       │ users.id   │
│ total      │ numeric   │ NO       │            │
└────────────┴───────────┴──────────┴────────────┘
```

### 3. Generate

```bash
# Generate and insert 100 rows per table
seedforge generate --rows 100

# Preview without inserting
seedforge generate --rows 10 --dry-run

# Export to SQL file
seedforge generate --rows 1000 --export sql

# Export to JSON
seedforge generate --rows 1000 --export json

# Deterministic (same data every time)
seedforge generate --rows 100 --seed 42

# Only specific tables (auto-includes FK parents)
seedforge generate --tables orders,payments --rows 50

# Clean tables before generating
seedforge generate --rows 100 --clean
```

## How It Works

1. **Schema introspection** — connects to PostgreSQL, reads `information_schema` to get tables, columns, types, FK relationships, UNIQUE/CHECK constraints, ENUMs
2. **Dependency graph** — builds a directed graph from FK relationships, runs topological sort to determine insertion order (parents first)
3. **Smart heuristics** — maps column names to appropriate Faker generators (`email` → realistic email, `phone` → phone number, `created_at` → recent datetime)
4. **FK resolution** — child rows automatically reference real IDs from already-generated parent rows
5. **Batch insert** — uses `execute_values` for fast bulk insertion with proper transaction handling

## Column Name Heuristics

SeedForge automatically detects what kind of data to generate based on column names:

| Column name | Generated data |
|---|---|
| `email` | `john.smith@example.com` |
| `phone`, `mobile` | `+1-555-0123` |
| `first_name` | `John` |
| `last_name` | `Smith` |
| `username` | `jsmith42` |
| `address`, `street` | `123 Main St, Apt 4` |
| `city` | `San Francisco` |
| `country` | `United States` |
| `price`, `amount`, `total` | `49.99` |
| `url`, `website` | `https://example.com` |
| `avatar`, `image_url` | `https://picsum.photos/seed/123/400/300` |
| `created_at`, `updated_at` | Recent datetime |
| `is_active`, `verified` | `true` (85% bias) |
| `is_deleted`, `archived` | `false` (90% bias) |
| `password` | SHA-256 hash |
| `token`, `api_key` | Random hex string |
| `uuid`, `guid` | Valid UUID v4 |
| ...and 50+ more patterns | |

## Configuration

`.seedforge.yaml` (auto-created by `seedforge connect`):

```yaml
db_url: postgresql://user:pass@localhost:5432/mydb
default_rows: 100
default_schema: public
seed: 42  # optional, for deterministic generation
exclude_tables:
  - _prisma_migrations
  - django_migrations
custom_generators:
  users.role: 
    type: random_element
    values: [admin, user, moderator]
```

## Supported Databases

- [x] PostgreSQL
- [ ] MySQL (coming soon)
- [ ] SQLite (coming soon)
- [ ] MongoDB (planned)

## Data Privacy

**Your data never leaves your machine.** SeedForge runs entirely locally — it connects directly to your database, generates data in memory, and inserts it. No cloud, no telemetry, no data collection.

## License

MIT

## Contributing

Issues and PRs welcome at [github.com/mynameisilhom/seedforge](https://github.com/mynameisilhom/seedforge).
