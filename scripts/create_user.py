import argparse
import sys

import pyodbc
from werkzeug.security import generate_password_hash

from config import Config


def create_user(username: str, password: str, role: str, budget_limit: float):
    connection = pyodbc.connect(Config.DATABASE_CONNECTION)
    cursor = connection.cursor()
    cursor.execute("SELECT COUNT(1) FROM Users WHERE username = ?", (username,))
    if cursor.fetchone()[0] > 0:
        print("User already exists.")
        return
    cursor.execute(
        "INSERT INTO Users (username, password_hash, role, budget_limit) VALUES (?, ?, ?, ?)",
        (username, generate_password_hash(password), role, budget_limit),
    )
    connection.commit()
    cursor.close()
    connection.close()
    print(f"Created user {username} with role {role}.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a user for the finance tracker.")
    parser.add_argument("username")
    parser.add_argument("password")
    parser.add_argument("--role", choices=["user", "admin"], default="user")
    parser.add_argument("--budget", type=float, default=2000)
    args = parser.parse_args()
    try:
        create_user(args.username, args.password, args.role, args.budget)
    except pyodbc.Error as exc:
        print("Database error:", exc, file=sys.stderr)


if __name__ == "__main__":
    main()
