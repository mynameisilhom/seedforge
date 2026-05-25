"""AI-слой: Claude анализирует схему и генерирует контекстно-зависимые данные.

Используется как premium-фича. Отправляет только метаданные схемы (имена таблиц/колонок),
НЕ реальные данные пользователя.
"""

import json
import os


def get_ai_generators(tables: dict, api_key: str | None = None) -> dict:
    """Попросить Claude проанализировать схему и предложить генераторы.

    Возвращает dict: {"table.column": {"generator": "...", "args": {...}}}
    """
    api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return {}

    # Собираем метаданные схемы (только имена, типы, связи — НЕ данные)
    schema_desc = _build_schema_description(tables)

    try:
        import anthropic
        client = anthropic.Anthropic(api_key=api_key)

        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=4096,
            messages=[{
                "role": "user",
                "content": f"""Analyze this database schema and suggest realistic test data generators for each column.

Schema:
{schema_desc}

For each column, suggest what kind of realistic data should be generated.
Focus on columns where the name alone isn't enough to determine the right generator
(e.g., "name" in an "organizations" table should be a company name, not a person name).

Return a JSON object where keys are "table.column" and values have:
- "generator": one of the Faker methods (e.g., "company", "name", "sentence") or a custom description
- "example": an example value
- "values": (optional) a list of realistic values to choose from (for status/type/role fields)

Only include columns where your suggestion differs from the obvious default.
Return ONLY valid JSON, no markdown, no explanation."""
            }],
        )

        text = response.content[0].text.strip()
        # Убираем markdown если есть
        if text.startswith("```"):
            text = text.split("\n", 1)[1]
            text = text.rsplit("```", 1)[0]

        return json.loads(text)

    except ImportError:
        return {}
    except Exception:
        return {}


def generate_with_ai(
    table_name: str,
    columns: list[dict],
    row_count: int,
    api_key: str | None = None,
    context: str = "",
) -> list[dict] | None:
    """Генерировать данные для таблицы через Claude.

    Используется для небольших таблиц (до 50 строк) где нужна высокая реалистичность.
    Для больших объёмов используем rule-based генерацию.
    """
    api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return None

    # Ограничиваем до 50 строк для AI-генерации (стоимость)
    row_count = min(row_count, 50)

    col_desc = ", ".join(
        f"{c['name']} ({c['type']}{'?' if c.get('nullable') else ''})"
        for c in columns
    )

    try:
        import anthropic
        client = anthropic.Anthropic(api_key=api_key)

        prompt = f"""Generate {row_count} realistic rows for the "{table_name}" table.
Columns: {col_desc}
{f"Context: {context}" if context else ""}

Requirements:
- Data must be realistic and internally consistent
- If column is a name in an organization table, use company names
- If column is a status, use realistic statuses
- Dates should be recent (within last 2 years)
- Respect nullable columns (occasionally set to null)

Return a JSON array of objects. Each object has column names as keys.
Return ONLY valid JSON, no markdown, no explanation."""

        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=8192,
            messages=[{"role": "user", "content": prompt}],
        )

        text = response.content[0].text.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1]
            text = text.rsplit("```", 1)[0]

        return json.loads(text)

    except ImportError:
        return None
    except Exception:
        return None


def _build_schema_description(tables: dict) -> str:
    """Построить текстовое описание схемы для AI."""
    lines = []
    for table_name, table in tables.items():
        cols = []
        for col in table.columns:
            parts = [f"{col.name} {col.data_type}"]
            if col.is_primary:
                parts.append("PK")
            if col.fk_table:
                parts.append(f"FK→{col.fk_table}.{col.fk_column}")
            if not col.nullable:
                parts.append("NOT NULL")
            if col.is_unique:
                parts.append("UNIQUE")
            if col.enum_values:
                parts.append(f"ENUM({', '.join(col.enum_values[:5])})")
            cols.append(" ".join(parts))

        lines.append(f"TABLE {table_name}:")
        for c in cols:
            lines.append(f"  - {c}")
        lines.append("")

    return "\n".join(lines)
