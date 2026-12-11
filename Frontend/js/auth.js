let accessToken = null;

let refreshPromise = null;


// SET ACCESS TOKEN

function setAccessToken(token) {

    accessToken = token;

}


// REFRESH ACCESS TOKEN

async function refreshAccessToken() {

    if (refreshPromise) {

        return refreshPromise;

    }

    refreshPromise = (async function() {

        try {

            const response = await fetch("/api/v1/auth/refresh", {

                method: "POST",

                credentials: "same-origin",

                cache: "no-store"

            });


            if (!response.ok) {

                accessToken = null;

                return false;

            }


            const data = await response.json();


            if (!data.access_token) {

                accessToken = null;

                return false;

            }


            setAccessToken(data.access_token);

            return true;


        } catch (error) {

            accessToken = null;

            return false;

        }

    })();


    try {

        return await refreshPromise;

    } finally {

        refreshPromise = null;

    }

}


// REDIRECT TO LOGIN

function redirectToLogin() {

    accessToken = null;

    window.location.replace("/ui/login.html");

}


// AUTHENTICATED API REQUEST

async function authenticatedFetch(url, options = {}) {

    if (!accessToken) {

        const refreshed = await refreshAccessToken();

        if (!refreshed) {

            redirectToLogin();

            throw new Error("Session unavailable.");

        }

    }


    const requestToken = accessToken;


    const headers = new Headers(options.headers || {});

    headers.set("Authorization", `Bearer ${requestToken}`);


    let response = await fetch(url, {

        ...options,

        headers: headers,

        credentials: "same-origin",

        cache: "no-store"

    });


    // REFRESH IF ACCESS TOKEN IS INVALID OR EXPIRED

    if (response.status === 401) {

        if (accessToken === requestToken || !accessToken) {

            const refreshed = await refreshAccessToken();

            if (!refreshed) {

                redirectToLogin();

                throw new Error("Session expired.");

            }

        }


        headers.set("Authorization", `Bearer ${accessToken}`);


        response = await fetch(url, {

            ...options,

            headers: headers,

            credentials: "same-origin",

            cache: "no-store"

        });


        if (response.status === 401) {

            redirectToLogin();

            throw new Error("Authentication failed.");

        }

    }


    return response;

}


// LOGOUT CURRENT SESSION

async function logout() {

    const response = await fetch("/api/v1/auth/logout", {

        method: "POST",

        credentials: "same-origin"

    });


    if (!response.ok) {

        throw new Error("Logout failed.");

    }


    redirectToLogin();

}


// LOGOUT ALL SESSIONS

async function logoutAll() {

    const response = await authenticatedFetch(

        "/api/v1/auth/logout-all",

        {
            method: "POST"
        }

    );


    if (!response.ok) {

        throw new Error("Logout from all devices failed.");

    }


    redirectToLogin();

}