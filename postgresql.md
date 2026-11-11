# PostgreSQL CLI & Service Management Guide (Linux Mint / Ubuntu)

Is guide mein Linux Mint aur Ubuntu systems par PostgreSQL ko terminal/CLI ke zariye manage karne ki saari zaroori commands shamil hain.

---

## 1. System Service Commands (`systemctl`)

PostgreSQL service ko control, check aur restart karne ke liye yeh commands use karein. Note karein ke background service ke liye command mein **`postgresql`** istemal hota hai.

| Task | Command | Description |
| :--- | :--- | :--- |
| **Status Check** | `sudo systemctl status postgresql` | Service ka current status check karein (active, inactive, running, etc.). |
| **Start Service** | `sudo systemctl start postgresql` | PostgreSQL service ko start karein. |
| **Stop / Close Service** | `sudo systemctl stop postgresql` | Service ko completely stop/close karein. |
| **Restart Service** | `sudo systemctl restart postgresql` | Service ko restart karein (config changes apply karne ke liye best hai). |
| **Reload Config** | `sudo systemctl reload postgresql` | Active connections ko disconnect kiye bina configurations reload karein. |
| **Enable on Boot** | `sudo systemctl enable postgresql` | System boot/start hote hi service ko automatically start karne ke liye. |
| **Disable on Boot** | `sudo systemctl disable postgresql` | Boot par auto-start band karne ke liye. |

---

## 2. PostgreSQL Shell (`psql`) Access Commands

PostgreSQL Terminal (Shell) mein enter aur exit hone ke tareeqay:

```bash
# Default superuser 'postgres' ke tor par psql environment mein enter hone ke liye:
sudo -i -u postgres psql

# Specific database aur user ke saath connect hone ke liye (Password mange ga):
psql -U username -d database_name -h localhost

# psql shell se bahar nikalne (exit) ke liye (psql ke andar type karein):
\q
```

---

## 3. Essential Meta-Commands (Inside `psql`)

`psql` prompt (`postgres=#` ya `dbname=>`) ke andar information dekhne ke liye shortcuts:

* `\l` — Sabhi databases ki list dekhein.
* `\c dbname` — Database change/switch karein (`dbname` se connect hon).
* `\dt` — Current database ki sabhi tables ki list dekhein.
* `\du` — Sabhi database users aur un ke roles/roles-permissions dekhein.
* `\d tablename` — Kisi specific table ka schema / structure (columns, types) dekhein.
* `\?` — Built-in `psql` meta-commands ka help menu dekhein.
* `\h` — SQL syntax help (e.g., `\h CREATE TABLE`).

---

## 4. User & Database Administration (SQL Commands)

Is section ki SQL commands `psql` terminal ke andar run hon gi (har command ke aakhir mein semicolon `;` zaroori hai):

### User Operations
```sql
-- Naya User banana (Password ke saath)
CREATE USER myuser WITH ENCRYPTED PASSWORD 'mypassword';

-- User ka Password change/update karna
ALTER USER myuser WITH PASSWORD 'newpassword';

-- User Delete karna
DROP USER myuser;
```

### Database Operations
```sql
-- Naya Database banana (Owner set kar ke)
CREATE DATABASE my_database OWNER myuser;

-- Database par Privileges grant karna
GRANT ALL PRIVILEGES ON DATABASE my_database TO myuser;

-- Database Delete karna
DROP DATABASE my_database;
```

---

## 5. CRUD Operations (Data Querying & Editing)

Table banana, data insert karna, check karna, update aur delete karna:

```sql
-- 1. Table Create karna
CREATE TABLE employees (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    designation VARCHAR(50),
    salary NUMERIC(10, 2)
);

-- 2. Data Insert (Create) karna
INSERT INTO employees (name, designation, salary) 
VALUES 
('Ali Khan', 'Developer', 85000.00),
('Sara Ahmed', 'Designer', 75000.00);

-- 3. Data Query (Read/Select) karna
SELECT * FROM employees;
SELECT name, salary FROM employees WHERE salary > 80000;

-- 4. Data Update (Modify) karna
UPDATE employees 
SET salary = 90000.00 
WHERE name = 'Ali Khan';

-- 5. Data Delete (Remove) karna
DELETE FROM employees WHERE id = 2;

-- Table completely drop karna
DROP TABLE employees;
```

---

## 6. Database Backup & Restore Utility Commands

Yeh commands **normal Linux terminal** par run hon gi (psql ke bahar):

### Database Backup (`pg_dump`)
```bash
# Database ka SQL dump backup file banana
pg_dump -U postgres -d my_database > my_database_backup.sql
```

### Database Restore (`psql`)
```bash
# Pehle target database create karein (agar exist nahi karta)
createdb -U postgres my_database

# Restore backup SQL file
psql -U postgres -d my_database < my_database_backup.sql
```