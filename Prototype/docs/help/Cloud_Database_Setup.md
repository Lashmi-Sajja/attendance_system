# Cloud Database Setup & Backend Configuration Guide (Python)

This guide details how to set up a free PostgreSQL database on Railway.app and configure your Python backend to connect to it using a `.env` file.

---

## **Part 1: Setting Up a Free PostgreSQL Database on Railway.app**

Railway offers a generous free tier that includes a PostgreSQL database and does not require a credit card to get started.

### **Step-by-Step Setup**

1.  **Sign Up**: Go to [railway.app](https://railway.app) and sign up with your GitHub account.

2.  **Create a Project**: From your dashboard, click **"Start a New Project"** and select **"Provision PostgreSQL"**. Railway will instantly create a new PostgreSQL database service for you.

3.  **Get Connection URL**:
    *   Click on the new PostgreSQL service in your project canvas.
    *   Navigate to the **"Connect"** tab.
    *   Copy the **"Postgres Connection URL"**. It will look like this:
    `postgresql://postgres:YOUR_PASSWORD@containers-us-west-1.railway.app:5664/railway`

    *Note: Keep this URL secure! For our project, we need to make one small change for SQLAlchemy. The scheme should be `postgresql+psycopg2`. So, you will edit the copied URL to look like this:*
    `postgresql+psycopg2://postgres:YOUR_PASSWORD@containers-us-west-1.railway.app:5664/railway`

---

## **Part 2: Configuring Your Python Backend**

To keep database credentials secure, we will use a `.env` file to manage environment variables.

### **Step 2.1: Add Dependencies**

1.  Make sure your `backend_python/requirements.txt` file includes the necessary libraries for loading environment variables and connecting to the database.

    ```
    # requirements.txt
    fastapi
    python-dotenv
    SQLAlchemy
    psycopg2-binary
    # ... other dependencies
    ```

### **Step 2.2: Create the `.env` file**

1.  In the `backend_python` directory, create a new file named `.env`.

2.  Add the following variables.

    ```bash
    # backend_python/.env

    # Paste the MODIFIED Postgres Connection URL from Railway here
    # Remember to change the scheme to "postgresql+psycopg2://"
    DATABASE_URL="postgresql+psycopg2://postgres:YOUR_PASSWORD@containers-us-west-1.railway.app:5664/railway"

    # Secret for signing JWTs. Generate one using python.
    # python -c 'import secrets; print(secrets.token_hex(32))'
    JWT_SECRET="YOUR_SUPER_SECRET_KEY_FOR_JWTS"
    ```

### **Step 2.3: Configure the Application to Use Environment Variables**

We will create a central `config.py` file to load these settings.

1.  Create `backend_python/app/config.py`:

    ```python
    # backend_python/app/config.py
    import os
    from dotenv import load_dotenv

    load_dotenv()

    DATABASE_URL = os.getenv("DATABASE_URL")
    JWT_SECRET = os.getenv("JWT_SECRET")
    ```

2.  Use these settings in your database connection logic. In `backend_python/app/database.py`:

    ```python
    # backend_python/app/database.py
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from app.config import DATABASE_URL

    engine = create_engine(DATABASE_URL)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def get_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()
    ```

3.  Use the `JWT_SECRET` when creating and verifying tokens in `backend_python/app/core/security.py`.

---

## **Part 3: IMPORTANT - Update `.gitignore`**

To ensure you **never** commit secret credentials to Git, add the `.env` file to the project's `.gitignore`.

1.  Open the `.gitignore` file in the **root of the entire project**.
2.  Add this line to the end of the file:

    ```
    # Ignore local environment variables for the Python backend
    /backend_python/.env
    ```

Your backend is now configured. When you run database migrations (e.g., with Alembic) or start the FastAPI server, it will connect to your cloud database on Railway. Each team member will need their own `.env` file to run the project.