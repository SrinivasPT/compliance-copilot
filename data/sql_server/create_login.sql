-- Switch to the target database
USE grc_copilot;
GO

-- Create a server-level login (if it doesn't exist)
CREATE LOGIN grc_copilot_user 
WITH PASSWORD = 'one_grc_user_171';  -- Use a strong password
GO

-- Create the database user mapping to the login
CREATE USER grc_copilot_user 
FOR LOGIN grc_copilot_user;
GO

-- Grant permissions (example - adjust as needed)
-- Basic read access
ALTER ROLE db_datareader ADD MEMBER grc_copilot_user;
-- Basic write access
ALTER ROLE db_datawriter ADD MEMBER grc_copilot_user;
GO