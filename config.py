import os

class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'change-me-personal-finance')
    DATABASE_CONNECTION = os.getenv(
        'DATABASE_CONNECTION',
        'DRIVER={ODBC Driver 18 for SQL Server};SERVER=localhost;DATABASE=PersonalFinance;UID=sa;PWD=yourStrong(!)Password;'
    )
    BUDGET_DEFAULT_LIMIT = float(os.getenv('BUDGET_DEFAULT_LIMIT', '2000'))
