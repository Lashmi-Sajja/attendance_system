# Prototype Technology Stack

This document details the chosen technology stack for the Automated Facial Recognition Attendance System prototype.

## 1. Frontend (Web): HTML, CSS, JavaScript (as a Progressive Web App)

-   **Technology**: Standard web technologies – HTML for structure, CSS for styling, and JavaScript for interactivity and API communication. The app will be built as a Progressive Web App (PWA) to provide an app-like experience.
-   **Rationale**:
    -   **Cross-Platform Accessibility**: HTML, CSS, and JavaScript offer a highly accessible and widely supported platform for creating user interfaces that can run in any modern web browser.
    -   **App-Like Experience (PWA)**: By implementing PWA features like a Service Worker and a Web App Manifest, the web application can be installed on a user's home screen, launched like a native app, and can even offer offline capabilities. This provides the convenience of a mobile app without the need for an app store.
    -   **Rapid Prototyping**: These technologies allow for quick development and iteration of UI/UX, which is ideal for a prototype aiming to demonstrate core functionality swiftly.
    -   **Direct Camera Access (via WebRTC)**: Modern browsers support WebRTC, enabling direct access to device cameras for capturing facial images for login and attendance verification within the web application.
    -   **Simplified Deployment**: Web applications can be deployed easily to a web server, accessible via a URL, simplifying distribution and testing compared to native mobile applications for a prototype.

## 2. Backend: Python

-   **Technology**: Python, with the FastAPI framework, will be used for the backend server logic.
-   **Rationale**:
    -   **Rapid Development**: FastAPI's modern design and automatic interactive API documentation (via Swagger UI and ReDoc) allow for extremely fast development and testing cycles.
    -   **High Performance**: FastAPI is one of the highest-performing Python frameworks available, built on top of Starlette for production-ready asynchronous speed. This is suitable for handling concurrent attendance requests.
    -   **Rich Ecosystem**: Python has an extensive ecosystem of libraries for everything from database interaction (SQLAlchemy) to machine learning and cryptography, making it a versatile choice for the project's needs.
    -   **Type Safety**: By leveraging Python type hints, FastAPI provides data validation, serialization, and editor support, reducing runtime errors.

## 3. Database: PostgreSQL

-   **Technology**: PostgreSQL will be used as the relational database.
-   **Rationale**:
    -   **Powerful and Reliable**: PostgreSQL is a mature, open-source object-relational database system known for its reliability and performance. It is well-suited for storing the structured data of the prototype (users, timetable, attendance records).
    -   **Vector Support**: Its `pgvector` extension allows for the efficient storage and querying of the vector embeddings required for the facial recognition workflow.
    -   **Ecosystem and Compatibility**: PostgreSQL is widely supported in the Python ecosystem with mature libraries like SQLAlchemy (ORM) and drivers like `psycopg2` or `asyncpg`, providing seamless integration.

## 4. Authentication: Passwordless JWT via Facial Scan

-   **Technology**: The Python backend will implement a passwordless authentication system. A user will log in by providing their facial embedding, and the backend will issue a JSON Web Token (JWT) upon successful identification.
-   **Rationale**:
    -   **Unified Experience**: This approach unifies the application's core identity mechanism around facial recognition, providing a seamless and modern user experience without passwords.
    -   **Strong Security**: It ties authentication directly to a user's biometric data, which is more secure than a password for this prototype's context.
    -   **Backend-Driven Roles**: When the backend identifies a user from their facial embedding, it retrieves their pre-assigned role (`student` or `faculty`) from the database.
    -   **JWT for Session Management**: Upon successful identification, a signed JWT containing the user's ID and role is issued. This stateless token is used to authorize all subsequent API requests, fitting perfectly with a modern API architecture.
    -   **Robust Libraries**: Python's ecosystem provides mature, secure libraries like `python-jose` for JWT generation and validation.