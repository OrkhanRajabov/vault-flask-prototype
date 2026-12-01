# Web Prototype: Flask + HashiCorp Vault + PostgreSQL on Docker (hello)

A single-run Python prototype hosted on a headless Debian Linux VM. It spins up Docker containers for **PostgreSQL** and **HashiCorp Vault**, serves a web form, encrypts submitted passwords via Vault's Transit Secrets Engine, and stores user records in the database.

---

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

System packages installed on Debian: 
```
sudo apt update
sudo apt install -y docker.io python3-pip python3-psycopg2 python3-flask # you can pass this if you have these installed
sudo systemctl enable --now docker # also this
sudo pip3 install hvac --break-system-packages
```
## 4. VM Network & Port Forwarding setup (pass this if you don't use VM)
SSH Access: Host Port 2222> Guest Port 22 
add from network manager in vm settings

``` 
ssh -p 2222 -L 5000:127.0.0.1:5000 akus@127.0.0.1
```
## 5. Make directions(skip these if you download from github)
```
mkdir prototype
cd prototype 
mkdir templates
``` 
add those two files there 
## 6. Start web server 
```
cd ~/prototype 
sudo python3 app.py
```

# Open http://127.0.0.1:5000 in your browser( or host browser)
Enter data(Name, Surname, Age, Password)
 
Once hit submit , the Password will go to hashivault as base64, and enrypted

    NOTE: Every time you CTRL+C it resets, and data is erased. 

## 7. Vertification
View record saved in db
```
sudo docker exec -it proto-db psql -U admin -d prototypedb -c "SELECT * FROM users;"
```

Decrypt the latest stored password via HashiCorp Vault:

```
CIPHER=$(sudo docker exec proto-db psql -U admin -d prototypedb -t -A -c "SELECT encrypted_password FROM users ORDER BY id DESC LIMIT 1;") && \
sudo docker exec -e VAULT_ADDR='[http://127.0.0.1:8200](http://127.0.0.1:8200)' -e VAULT_TOKEN='root' proto-vault \
  vault write -field=plaintext transit/decrypt/user-password-key ciphertext="$CIPHER" | base64 -d && echo

```
