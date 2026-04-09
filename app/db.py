import pyodbc

from flask import current_app


class DatabaseError(Exception):
    pass


def _dict_from_row(cursor, row):
    if not row:
        return None
    columns = [column[0] for column in cursor.description]
    return dict(zip(columns, row))


def _get_connection():
    try:
        return pyodbc.connect(current_app.config["DATABASE_CONNECTION"])
    except pyodbc.Error as exc:
        raise DatabaseError("Unable to connect to SQL Server") from exc


def fetch_one(query, params=None):
    params = params or ()
    conn = _get_connection()
    cursor = conn.cursor()
    cursor.execute(query, params)
    row = cursor.fetchone()
    result = _dict_from_row(cursor, row)
    cursor.close()
    conn.close()
    return result


def fetch_all(query, params=None):
    params = params or ()
    conn = _get_connection()
    cursor = conn.cursor()
    cursor.execute(query, params)
    columns = [column[0] for column in cursor.description]
    rows = cursor.fetchall()
    result = [dict(zip(columns, row)) for row in rows]
    cursor.close()
    conn.close()
    return result


def execute(query, params=None):
    params = params or ()
    conn = _get_connection()
    cursor = conn.cursor()
    cursor.execute(query, params)
    conn.commit()
    cursor.close()
    conn.close()
