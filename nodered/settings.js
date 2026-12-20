const bcrypt = require("bcryptjs");

const nrUser = process.env.NODERED_USER || "admin";
const nrPass = process.env.NODERED_PASSWORD || "SmartEnvNR2026";
const nrHash = bcrypt.hashSync(nrPass, 8);

module.exports = {
    // Port d'écoute interne de Node-RED
    uiPort: process.env.PORT || 1880,

    // Protection de l'éditeur Node-RED (http://localhost:1880)
    adminAuth: {
        type: "credentials",
        users: [{
            username: nrUser,
            password: nrHash,
            permissions: "*"
        }]
    },

    // Protection du Dashboard et des routes HTTP (http://localhost:1880/dashboard)
    httpNodeAuth: {
        user: nrUser,
        pass: nrHash
    },

    // Active l'utilisation des variables d'environnement (.env) dans les flows
    flowFile: "/data/flows/smart_env_flows.json",
    credentialSecret: process.env.NODERED_PASSWORD || "SmartEnvSecret",

    logging: {
        console: {
            level: "info",
            metrics: false,
            audit: false
        }
    },

    editorTheme: {
        projects: {
            enabled: false
        }
    }
};