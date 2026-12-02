"""Shared SQLAlchemy declarative Base and geospatial column types."""

from typing import Any

from sqlalchemy import Text, types
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


class _PostGISGeographyPoint(types.UserDefinedType):
    """Native PostGIS GEOGRAPHY(POINT, 4326) column type without GeoAlchemy2 table hooks."""

    cache_ok = True

    def get_col_spec(self, **_kw: Any) -> str:
        return "GEOGRAPHY(POINT, 4326)"


class GeographyPoint(types.TypeDecorator):
    """Cross-dialect column type for PostGIS GEOGRAPHY(POINT, 4326).

    Uses native PostGIS GEOGRAPHY(POINT, 4326) on PostgreSQL
    and stores WKT 'SRID=4326;POINT(lon lat)' as TEXT on SQLite for unit/API tests.
    """

    impl = Text
    cache_ok = True

    def load_dialect_impl(self, dialect: Any) -> Any:
        if dialect.name == "postgresql":
            return dialect.type_descriptor(_PostGISGeographyPoint())
        return dialect.type_descriptor(Text())

    def process_bind_param(self, value: Any, dialect: Any) -> Any:
        if value is None:
            return None
        if isinstance(value, tuple) and len(value) == 2:
            lon, lat = value
            return f"SRID=4326;POINT({lon} {lat})"
        return str(value)

    def process_result_value(self, value: Any, dialect: Any) -> Any:
        if value is None:
            return None
        return str(value)


class JSONBType(types.TypeDecorator):
    """Uses PostgreSQL JSONB in production and JSON/TEXT in SQLite tests."""

    impl = types.JSON
    cache_ok = True

    def load_dialect_impl(self, dialect: Any) -> Any:
        if dialect.name == "postgresql":
            return dialect.type_descriptor(postgresql.JSONB())
        return dialect.type_descriptor(types.JSON())
