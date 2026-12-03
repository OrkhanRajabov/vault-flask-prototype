# Web Prototype: Flask + HashiCorp Vault + PostgreSQL on Docker 

A single-run Python prototype hosted on a headless Debian Linux VM. It spins up Docker containers for **PostgreSQL** and **HashiCorp Vault**, serves a web form, encrypts submitted passwords via Vault's Transit Secrets Engine, and stores user records in the database.

---
## Demo

**1. Form**

![Form](images/LandingPage.png)

**2. Encrypted result**

![Encrypted result](images/encrypt.png)

**3. Record in the database**

![Database row](images/database.png)

**4. Decrypted with Vault**

![Decrypt](images/decrypt.png)
---
## How to get the project:
  ```
  git clone https://github.com/OrkhanRajabov/vault-flask-prototype.git
  cd vault-flask-prototype
  ```
## 1. Architecture & Data Flow

1. **Client Browser (Host Machine):** Connects to the Flask web app via port forwarding (`http://127.0.0.1:5000`).
2. **Web Backend (`app.py`):** Serves `templates/index.html` and processes `POST /submit` form requests.
3. **Encryption (`proto-vault` container):** Receives the plain-text password from Flask, encrypts it using the Transit engine (`user-password-key`), and returns a ciphertext string (`vault:v1:...`).
4. **Database (`proto-db` container):** Stores `name`, `surname`, `age`, and the Vault `encrypted_password` in the `users` table inside `prototypedb`.

---

## 2. Project Structure

```text
~/prototype/
├── templates/
│   └── index.html       # HTML form with embedded CSS
├── app.py               # Infrastructure setup, encryption logic, and Flask server
└── README.md            # Project documentation
```
## 3. Prerequisites and Dependencies 

System packages for Debian(Skip this step if the packages are already installed.): 
```
sudo apt update
sudo apt install -y docker.io python3-pip python3-psycopg2 python3-flask 
sudo systemctl enable --now docker 
sudo pip3 install hvac --break-system-packages
```
## 4. VM Network & Port Forwarding setup ("Skip this section if you are not using a VM")
SSH Access: Host Port 2222> Guest Port 22 
VirtualBox → Settings → Network → Adapter 1 → Advanced → Port Forwarding: Host port 2222 → Guest port 22.

Forward the web app's port to your host, so you can open it in your own browser:
``` 
ssh -p 2222 -L 5000:127.0.0.1:5000 akus@127.0.0.1
```
## 5. Create the project folders(Skip this section if you downloaded from github)
```
mkdir prototype
cd prototype 
mkdir templates
``` 
Put app.py in prototype/ and index.html in prototype/templates/.

## 6. Start web server 
```
cd ~/prototype 
sudo python3 app.py
```

1. Open http://127.0.0.1:5000 in your browser.

2. Enter your name, surname, age and password.

3. Click Submit. The password is base64-encoded, sent to HashiCorp Vault and encrypted.

**NOTE: Each time app.py starts, the containers are removed and recreated, so previously saved data is erased.**

## 7. Verification
View record saved in db
```
sudo docker exec -it proto-db psql -U admin -d prototypedb -c "SELECT * FROM users;"
```

Decrypt the latest stored password via HashiCorp Vault:

```
CIPHER=$(sudo docker exec proto-db psql -U admin -d prototypedb -t -A -c "SELECT encrypted_password FROM users ORDER BY id DESC LIMIT 1;") && \
sudo docker exec -e VAULT_ADDR="http://127.0.0.1:8200" -e VAULT_TOKEN="root" proto-vault \
  vault write -field=plaintext transit/decrypt/user-password-key ciphertext="$CIPHER" | base64 -d && echo

```

## Note
  **This is a learning prototype. The Vault root token, database password and dev mode are demo values only, and the app is not meant for production use.**
