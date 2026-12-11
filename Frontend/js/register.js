const registerForm = document.getElementById("registerForm");

const message = document.getElementById("message");

const registerButton = document.getElementById("registerButton");


registerForm.addEventListener("submit", async function(event) {

    event.preventDefault();

    message.textContent = "";

    const fullName = document.getElementById("fullName").value.trim();

    const email = document.getElementById("email").value.trim();

    const password = document.getElementById("password").value;

    const confirmPassword =
        document.getElementById("confirmPassword").value;


    // VALIDATE REQUIRED FIELDS

    if (!fullName || !email || !password || !confirmPassword) {

        message.style.color = "red";

        message.textContent = "All fields are required.";

        return;
    }


    // VALIDATE PASSWORD LENGTH

    if (password.length < 15 || password.length > 128) {

        message.style.color = "red";

        message.textContent =
            "Password must contain 15 to 128 characters.";

        return;
    }


    // VALIDATE PASSWORD MATCHING

    if (password !== confirmPassword) {

        message.style.color = "red";

        message.textContent = "Passwords do not match.";

        return;
    }


    // DISABLE BUTTON DURING REQUEST

    registerButton.disabled = true;

    registerButton.textContent = "Registering...";


    try {

        const response = await fetch("/api/v1/auth/register", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({

                full_name: fullName,

                email: email,

                password: password

            })
        });


        const data = await response.json();


        if (response.status === 201) {

            message.style.color = "green";

            message.textContent =
                "Registration successful. Redirecting to login...";

            registerForm.reset();

            setTimeout(function() {

                window.location.href = "login.html";

            }, 1500);

            return;
        }


        // DISPLAY BACKEND ERROR

        message.style.color = "red";

        message.textContent =
            typeof data.detail === "string"
                ? data.detail
                : "Registration failed. Please check your details.";


    } catch (error) {

        message.style.color = "red";

        message.textContent =
            "Unable to connect to the server. Please try again.";

    }


    registerButton.disabled = false;

    registerButton.textContent = "Register";

});