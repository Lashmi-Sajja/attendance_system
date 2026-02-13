# ngrok Setup Guide for Local HTTPS Testing

This guide explains how to set up and use `ngrok` to expose your local web server to a secure public URL (HTTPS). This is particularly useful for testing web applications that require a secure context (like camera access via `getUserMedia`) on mobile devices or other external environments.

## What is ngrok?

`ngrok` is a cross-platform application that creates secure tunnels from a public endpoint (that is, an HTTPS URL) to a locally running web service. This allows you to expose your local development server to the internet, making it accessible from anywhere, securely, and without deploying it.

## Why use ngrok for this project?

As discussed, `getUserMedia` (the API for accessing your device's camera) typically requires a **secure context** (HTTPS). When you access your locally running frontend via an IP address (`http://your-ip-address:port`) on your mobile phone, it is often considered an insecure context by modern browsers, leading to camera access being blocked. `ngrok` solves this by providing an HTTPS URL that tunnels to your local HTTP server.

## Installation

1.  **Download ngrok:**
    Go to the official `ngrok` website: [https://ngrok.com/download](https://ngrok.com/download)
    Download the appropriate version for your operating system.

2.  **Unzip and Add to PATH:**
    *   **Linux/macOS:** Unzip the downloaded file and move the `ngrok` executable to a directory included in your system's `PATH` (e.g., `/usr/local/bin` or `~/bin`).
        ```bash
        unzip /path/to/ngrok.zip
        sudo mv ngrok /usr/local/bin/
        ```
    *   **Windows:** Unzip `ngrok.exe` and place it in a directory you can easily access, or add its location to your system's `PATH` environment variable.

3.  **Verify Installation:**
    Open a new terminal or command prompt and type:
    ```bash
    ngrok -v
    ```
    You should see the `ngrok` version number, confirming it's installed correctly.

## Authentication (Authtoken)

`ngrok` requires an authtoken to connect your `ngrok` client to your account. This provides you with more stable URLs and other features.

1.  **Sign up for ngrok:** If you haven't already, sign up for a free `ngrok` account here: [https://dashboard.ngrok.com/signup](https://dashboard.ngrok.com/signup)
2.  **Get Your Authtoken:** After signing up and logging in, you'll find your authtoken on your `ngrok` dashboard: [https://dashboard.ngrok.com/get-started/your-authtoken](https://dashboard.ngrok.com/get-started/your-authtoken)
3.  **Connect Your Account:** In your terminal, run the command provided on your dashboard (it will look something like this):
    ```bash
    ngrok config add-authtoken <YOUR_AUTHTOKEN>
    ```
    Replace `<YOUR_AUTHTOKEN>` with your actual token. You only need to do this once per machine.

## Using ngrok to Expose Your Local Server

Before starting `ngrok`, ensure your frontend web server is running locally. In our case, the Python HTTP server for the frontend should be active.

1.  **Start your local frontend server:**
    If it's not already running, navigate to your frontend directory and start the Python HTTP server on a specific port (e.g., 8001):
    ```bash
    cd Prototype/frontend
    python3 -m http.server 8001
    ```
    *(Note: This command runs the server in the foreground. You might want to run it in the background using `python3 -m http.server 8001 &` if you need to use the same terminal window.)*

2.  **Start ngrok:**
    Open a **new terminal window** (or use the one where you added the authtoken if your Python server is in the background) and run `ngrok` to tunnel to your local server's port:
    ```bash
    ngrok http 8001
    ```
    If your frontend server is running on a different port, replace `8001` with the correct port number.

3.  **Access Your Application:**
    `ngrok` will display status information in your terminal, including a forwarding URL that looks like `https://xxxxxx.ngrok-free.app`. Copy this HTTPS URL and open it in your phone's browser. Your locally running frontend application will now be accessible securely over HTTPS on your phone.

## Stopping ngrok

To stop `ngrok`, simply go back to the terminal window where `ngrok http 8001` is running and press `Ctrl+C`. This will terminate the `ngrok` tunnel. Remember to also stop your local Python HTTP server if you no longer need it.
