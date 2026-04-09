CREATE DATABASE PersonalFinance;
GO
USE PersonalFinance;
GO

CREATE TABLE Users (
    id INT IDENTITY(1,1) PRIMARY KEY,
    username VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(50) NOT NULL DEFAULT 'user',
    budget_limit DECIMAL(18,2) NOT NULL DEFAULT 2000,
    created_at DATETIME2 DEFAULT GETDATE()
);

CREATE TABLE Transactions (
    id INT IDENTITY(1,1) PRIMARY KEY,
    user_id INT NOT NULL REFERENCES Users(id),
    transaction_type VARCHAR(20) NOT NULL,
    amount DECIMAL(18,2) NOT NULL,
    category VARCHAR(100) NOT NULL,
    transaction_date DATE NOT NULL,
    description VARCHAR(500),
    created_at DATETIME2 DEFAULT GETDATE()
);
