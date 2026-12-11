const message = document.getElementById("message");

const dashboardContent =
    document.getElementById("dashboardContent");

const welcomeMessage =
    document.getElementById("welcomeMessage");

const userId = document.getElementById("userId");

const userEmail = document.getElementById("userEmail");

const accountStatus =
    document.getElementById("accountStatus");

const checkSessionButton =
    document.getElementById("checkSessionButton");

const logoutButton =
    document.getElementById("logoutButton");

const logoutAllButton =
    document.getElementById("logoutAllButton");


// ORGANIZATION ELEMENTS

const accessMessage =
    document.getElementById("accessMessage");

const organizationSection =
    document.getElementById("organizationSection");

const organizationSelect =
    document.getElementById("organizationSelect");

const userRoles =
    document.getElementById("userRoles");

const featureContainer =
    document.getElementById("featureContainer");


let organizations = [];


// FEATURE AND PERMISSION MAPPING

const features = [

    { name: "View Dashboard", permission: "dashboard:view" },

    { name: "View Datasets", permission: "dataset:view" },

    { name: "Upload Dataset", permission: "dataset:upload" },

    { name: "Delete Dataset", permission: "dataset:delete" },

    { name: "Data Profiling", permission: "profiling:execute" },

    { name: "Data Assessment", permission: "assessment:execute" },

    { name: "Data Cleaning", permission: "cleaning:execute" },

    { name: "Manage Rules", permission: "rule:manage" },

    { name: "View Reports", permission: "report:view" },

    { name: "Export Reports", permission: "report:export" },

    { name: "Schedule Analysis", permission: "analysis:schedule" },

    { name: "Manage Users", permission: "user:manage" },

    { name: "Manage Roles", permission: "role:assign" },

    { name: "View Audit Logs", permission: "audit:view" }

];


// DISPLAY ORGANIZATION PERMISSIONS

function displayOrganizationAccess() {

    featureContainer.replaceChildren();

    userRoles.textContent = "";


    const selectedId = Number(organizationSelect.value);


    const organization = organizations.find(

        item => item.organization_id === selectedId

    );


    if (!organization) {

        return;

    }


    userRoles.textContent = organization.roles.join(", ");


    const permissions = new Set(organization.permissions);


    for (const feature of features) {

        if (permissions.has(feature.permission)) {

            const button = document.createElement("button");

            button.type = "button";

            button.textContent = feature.name;

            button.style.marginBottom = "8px";


            button.addEventListener("click", function() {

                accessMessage.textContent =
                    `${feature.name} — permission available. Module not implemented yet.`;

            });


            featureContainer.appendChild(button);

        }

    }


    if (featureContainer.children.length === 0) {

        accessMessage.textContent =
            "No feature permissions assigned.";

    } else {

        accessMessage.textContent =
            `${permissions.size} permissions assigned.`;

    }

}


// LOAD ORGANIZATION ACCESS

async function loadUserAccess() {

    organizations = [];

    organizationSection.hidden = true;

    organizationSelect.replaceChildren();

    featureContainer.replaceChildren();

    userRoles.textContent = "";

    accessMessage.textContent = "Loading permissions...";


    try {

        const response = await authenticatedFetch(

            "/api/v1/auth/me/access"

        );


        if (!response.ok) {

            throw new Error("Unable to retrieve permissions.");

        }


        const data = await response.json();


        organizations = data.organizations;


        if (organizations.length === 0) {

            accessMessage.textContent =
                "You are not a member of any organization. Please contact your administrator.";

            return;

        }


        for (const organization of organizations) {

            const option = document.createElement("option");

            option.value = organization.organization_id;

            option.textContent = organization.organization_name;

            organizationSelect.appendChild(option);

        }


        organizationSection.hidden = false;

        displayOrganizationAccess();


    } catch (error) {

        organizationSection.hidden = true;

        accessMessage.textContent = error.message;

    }

}


// SWITCH ORGANIZATION

organizationSelect.addEventListener(

    "change",

    displayOrganizationAccess

);


// LOAD AUTHENTICATED USER

async function loadDashboard() {

    dashboardContent.hidden = true;

    organizationSection.hidden = true;


    try {

        const response = await authenticatedFetch(

            "/api/v1/auth/me"

        );


        if (!response.ok) {

            throw new Error("Unable to load user information.");

        }


        const user = await response.json();


        welcomeMessage.textContent =
            `Welcome, ${user.full_name}`;

        userId.textContent = user.id;

        userEmail.textContent = user.email;

        accountStatus.textContent =
            user.is_active ? "Active" : "Inactive";


        dashboardContent.hidden = false;

        message.style.color = "green";

        message.textContent = "Your session is active.";


        await loadUserAccess();


    } catch (error) {

        dashboardContent.hidden = true;

        message.style.color = "red";

        message.textContent = error.message;

    }

}


// CHECK CURRENT SESSION

checkSessionButton.addEventListener("click", async function() {

    checkSessionButton.disabled = true;

    try {

        await loadDashboard();

    } finally {

        checkSessionButton.disabled = false;

    }

});


// LOGOUT CURRENT DEVICE

logoutButton.addEventListener("click", async function() {

    logoutButton.disabled = true;

    try {

        await logout();

    } catch (error) {

        message.style.color = "red";

        message.textContent = error.message;

    } finally {

        logoutButton.disabled = false;

    }

});


// LOGOUT ALL DEVICES

logoutAllButton.addEventListener("click", async function() {

    const confirmed = window.confirm(

        "Do you want to logout from all devices?"

    );


    if (!confirmed) {

        return;

    }


    logoutAllButton.disabled = true;


    try {

        await logoutAll();

    } catch (error) {

        message.style.color = "red";

        message.textContent = error.message;

    } finally {

        logoutAllButton.disabled = false;

    }

});


// INITIALIZE DASHBOARD

loadDashboard();