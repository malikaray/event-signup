
import bcrypt
import secrets
import getpass

password = getpass.getpass("Choose an admin password: ")
hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

print()
print("Copy these two lines into your .env file:")
print(f"ADMIN_PASSWORD_HASH='{hashed}'")
print(f"SECRET_KEY={secrets.token_hex(32)}")
