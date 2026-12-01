import subprocess
import time
import base64
import psycopg2
import hvac
from flask import Flask, render_template, request

app = Flask(__name__)

# Configuration
DB_CONFIG = {
    "dbname": "prototypedb",
    "user": "admin",
    "password": "secretpassword",
    "host": "127.0.0.1",
    "port": "5432"
}
VAULT_URL = "http://127.0.0.1:8200"
VAULT_TOKEN = "root"

def setup_infrastructure():
    print("[1/4] Starting Docker containers (Postgres & HashiCorp Vault)...")
    # Remove old containers if re-running
    subprocess.run(["docker", "rm", "-f", "proto-db", "proto-vault"], stderr=subprocess.DEVNULL)

    # Start PostgreSQL container
    subprocess.run([
        "docker", "run", "-d", "--name", "proto-db",
        "-e", f"POSTGRES_DB={DB_CONFIG['dbname']}",
        "-e", f"POSTGRES_USER={DB_CONFIG['user']}",
        "-e", f"POSTGRES_PASSWORD={DB_CONFIG['password']}",
        "-p", "5432:5432", "postgres:15-alpine"
    ], check=True)

    # Start HashiCorp Vault container (Dev mode)
    subprocess.run([
        "docker", "run", "-d", "--name", "proto-vault",
        "-e", f"VAULT_DEV_ROOT_TOKEN_ID={VAULT_TOKEN}",
        "-p", "8200:8200", "hashicorp/vault:latest"
    ], check=True)

    print("[2/4] Waiting for containers to initialize...")
    time.sleep(5)

    # Configure Vault Transit Engine for encryption
    print("[3/4] Configuring HashiCorp Vault encryption key...")
    vault_client = hvac.Client(url=VAULT_URL, token=VAULT_TOKEN)
    if "transit/" not in vault_client.sys.list_mounted_secrets_engines():
        vault_client.sys.enable_secrets_engine(backend_type="transit", path="transit")
    vault_client.secrets.transit.create_key(name="user-password-key")

    # Create Database Table
    print("[4/4] Creating database table...")
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            name VARCHAR(100),
            surname VARCHAR(100),
            age INT,
            encrypted_password TEXT
        );
    """)
    conn.commit()
    cur.close()
    conn.close()
    print("Setup complete!")

def encrypt_with_vault(plain_password: str) -> str:
    client = hvac.Client(url=VAULT_URL, token=VAULT_TOKEN)
    # Vault Transit requires base64 encoded plaintext
    b64_password = base64.b64encode(plain_password.encode("utf-8")).decode("utf-8")
    response = client.secrets.transit.encrypt_data(
        name="user-password-key",
        plaintext=b64_password
    )
    return response["data"]["ciphertext"]

@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")

@app.route("/submit", methods=["POST"])
def submit():
    name = request.form.get("name")
    surname = request.form.get("surname")
    age = int(request.form.get("age"))
    raw_password = request.form.get("password")

    # Encrypt password via HashiCorp Vault
    ciphertext = encrypt_with_vault(raw_password)

    # Store in PostgreSQL
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO users (name, surname, age, encrypted_password) VALUES (%s, %s, %s, %s)",
        (name, surname, age, ciphertext)
    )
    conn.commit()
    cur.close()
    conn.close()

    return f"Saved! Vault encrypted password stored as: <code>{ciphertext}</code>"

if __name__ == "__main__":
    setup_infrastructure()
    # host='0.0.0.0' exposes the server outside the headless VM
    app.run(host="0.0.0.0", port=5000)