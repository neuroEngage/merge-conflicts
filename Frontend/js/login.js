const loginForm = document.getElementById("loginForm");

const message = document.getElementById("message");

const loginButton = document.getElementById("loginButton");


loginForm.addEventListener("submit", async function(event) {

    event.preventDefault();

    message.textContent = "";


    const email = document.getElementById("email").value.trim();

    const password = document.getElementById("password").value;


    if (!email || !password) {

        message.style.color = "red";

        message.textContent = "Email and password are required.";

        return;

    }


    loginButton.disabled = true;

    loginButton.textContent = "Logging in...";


    try {

        const response = await fetch("/api/v1/auth/login", {

            method: "POST",

            credentials: "same-origin",

            headers: {

                "Content-Type": "application/json"

            },

            body: JSON.stringify({

                email: email,

                password: password

            })

        });


        const data = await response.json();


        if (response.ok && data.access_token) {

            message.style.color = "green";

            message.textContent = "Login successful!";


            loginForm.reset();


            window.location.replace("/ui/dashboard.html");

            return;

        }


        message.style.color = "red";

        message.textContent =
            typeof data.detail === "string"
                ? data.detail
                : "Login failed. Please try again.";


    } catch (error) {

        message.style.color = "red";

        message.textContent =
            "Unable to connect to the server.";


    } finally {

        loginButton.disabled = false;

        loginButton.textContent = "Login";

    }

});